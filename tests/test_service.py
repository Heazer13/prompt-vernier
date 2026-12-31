"""Testeur du service « Améliorer » v1. Python fourni avec Hermès et httpx ; serveur sur la boucle locale uniquement.

    '/Applications/Hermes Agent.app/Contents/Resources/agent-payload/venv/bin/python' -IB test_service.py

AMELIORER_SOUS_TEST=<dossier> permet de viser une copie corrigée du paquet.
"""
import importlib.util
if importlib.util.find_spec('httpx') is None:
    raise SystemExit('Client httpx absent. Utilise le Python de Hermès / Run with the Python shipped with Hermes (CONTRIBUTING).')
import json
import os
import re
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import types
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# ─── Bac à sable : avant tout import du paquet ─────────────────────────────
_BAC = tempfile.TemporaryDirectory(prefix='test-ameliorer-')
BAC = Path(_BAC.name).resolve()
os.environ['HERMES_HOME'] = str(BAC / 'maison')
os.environ['TMPDIR'] = str(BAC)
os.environ['COMMANDCODE_API_KEY'] = 'cle-factice-de-test'
(BAC / 'maison').mkdir()

_faux_events = types.ModuleType('hermes_cli.plugin_events')
ETAPES = []
_faux_events.broadcast_plugin_event = lambda *a, **k: ETAPES.append(a)
sys.modules['hermes_cli.plugin_events'] = _faux_events

PAQUET = Path(os.environ.get('AMELIORER_SOUS_TEST') or Path(__file__).resolve().parent / '../ameliorer-brouillon').resolve()
_spec = importlib.util.spec_from_file_location('sous_test', PAQUET / '__init__.py', submodule_search_locations=[str(PAQUET)])
A = importlib.util.module_from_spec(_spec)
sys.modules['sous_test'] = A
_spec.loader.exec_module(A)
moteur, texte = sys.modules['sous_test.moteur'], sys.modules['sous_test.texte']
fusion, controle = sys.modules['sous_test.fusion'], sys.modules['sous_test.controle']
chantiers, gestes = sys.modules['sous_test.chantiers'], sys.modules['sous_test.gestes']
M = moteur.Moteur

# Personne ne sort de la machine.
_vrai_connect = socket.create_connection


def _connect_local(adresse, *a, **k):
    if adresse[0] not in ('127.0.0.1', 'localhost'):
        raise AssertionError('sortie réseau interdite : %r' % (adresse,))
    return _vrai_connect(adresse, *a, **k)


socket.create_connection = _connect_local


# ─── Faux Command Code (flux SSE) ──────────────────────────────────────────────
class Appel:
    def __init__(self, h, corps):
        self.h, self.corps = h, corps
        self.modele = corps['model']
        self.message = corps['messages'][-1]['content']
        self.coupe = threading.Event()  # le client a raccroché

    @property
    def dictee(self):
        return re.search(r'<dictee>\n([\s\S]*?)\n</dictee>', self.message).group(1)

    def entetes(self, statut=200, chunked=True):
        cadre = 'Transfer-Encoding: chunked\r\n' if chunked else ''
        self.h.wfile.write(f'HTTP/1.1 {statut} X\r\nContent-Type: text/event-stream\r\n{cadre}Connection: close\r\n\r\n'.encode())
        self.chunked = chunked

    def brut(self, donnees: str):
        b = donnees.encode()
        self.h.wfile.write(b'%x\r\n%s\r\n' % (len(b), b) if self.chunked else b)
        self.h.wfile.flush()

    def evenement(self, contenu=None, fin=None, **delta):
        if contenu is not None:
            delta['content'] = contenu
        self.brut('data: ' + json.dumps({'choices': [{'delta': delta, 'finish_reason': fin}]}) + '\n\n')

    def terminer(self):
        if self.chunked:
            self.h.wfile.write(b'0\r\n\r\n')

    def repondre(self, contenu, fin='stop', done=True, chunked=True):
        self.entetes(chunked=chunked)
        for i in range(0, len(contenu), 4000):
            self.evenement(contenu[i:i + 4000])
        if fin:
            self.evenement(fin=fin)
        if done:
            self.brut('data: [DONE]\n\n')
        self.terminer()

    def refuser(self, statut, message='panne'):
        b = json.dumps({'error': {'message': message}}).encode()
        self.h.wfile.write(f'HTTP/1.1 {statut} X\r\nContent-Length: {len(b)}\r\nConnection: close\r\n\r\n'.encode() + b)

    def couper(self):
        self.h.connection.shutdown(socket.SHUT_RDWR)

    def couler_sans_fin(self):
        """Écrit un mot tous les 30 ms jusqu'à ce que le client raccroche."""
        try:
            self.entetes()
            fin = time.monotonic() + 8
            while time.monotonic() < fin:
                self.evenement('mot ')
                time.sleep(0.03)
        except OSError:
            self.coupe.set()


class Faux(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False

    def handle_error(self, *a):
        pass


class Gestionnaire(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        corps = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        appel = Appel(self, corps)
        self.server.appels.append(appel)
        self.close_connection = True
        try:
            self.server.scenario(appel)
        except OSError:
            appel.coupe.set()


def reperes(appel):
    return re.findall(r'⟦(?:BLOC|PIECE|LIEN|SECRET)\d+⟧', appel.dictee)


def parfait(appel):
    """Un modèle obéissant : il recopie la dictée (donc ses repères)."""
    appel.repondre('Fais ceci : ' + appel.dictee)


def fixe(sortie):
    return lambda appel: appel.repondre(sortie)


class Base(unittest.TestCase):
    MOTEURS = (M('commandcode', 'm1', 'Un', silence=5, patience=5),)

    def setUp(self):
        self.serveur = Faux(('127.0.0.1', 0), Gestionnaire)
        self.serveur.appels, self.serveur.scenario = [], parfait
        self.lache = threading.Event()
        threading.Thread(target=self.serveur.serve_forever, args=(0.05,), daemon=True).start()
        self._anciens = (moteur.COMMANDCODE, moteur.MOTEURS, moteur.PAUSE)
        moteur.COMMANDCODE = f'http://127.0.0.1:{self.serveur.server_address[1]}/v1'
        moteur.MOTEURS, moteur.PAUSE = self.MOTEURS, 0.02
        A._TRAVAUX.clear()

    def tearDown(self):
        self.lache.set()
        moteur.COMMANDCODE, moteur.MOTEURS, moteur.PAUSE = self._anciens
        self.serveur.shutdown()
        self.serveur.server_close()

    # aides
    def run_(self, dictee, **k):
        return A.ameliorer(dictee, **k)

    def envoye(self):
        return '\n'.join(a.message for a in self.serveur.appels)

    def plugin(self, inject=True):
        class Ctx:
            def __init__(s):
                s.rpc, s.commandes, s.injectes = {}, {}, []

            def register_rpc(s, nom, f):
                s.rpc[nom] = f

            def register_command(s, nom, f, **k):
                s.commandes[nom] = f

            def inject_message(s, contenu, **k):
                if isinstance(inject, Exception):
                    raise inject
                s.injectes.append((contenu, k))
                return inject
        ctx = Ctx()
        A.register(ctx)
        return ctx

    def base_sqlite(self, lignes):
        chemin = Path(tempfile.mkdtemp(dir=BAC)) / 'state.db'
        lien = sqlite3.connect(chemin)
        lien.execute('create table messages (id integer primary key, session_id text, role text, content text)')
        lien.executemany('insert into messages (session_id, role, content) values (?,?,?)',
                         [('s1', r, c) for r, c in lignes])
        lien.commit()
        lien.close()
        return chemin


def journal():
    f = BAC / 'maison/plugin-data' / A.ID / 'journal.jsonl'
    return f.read_text(encoding='utf-8', errors='replace') if f.exists() else ''


class T00BacASable(Base):
    def test_maison_temporaire(self):
        self.assertEqual(A._maison().resolve(), BAC / 'maison')


# ─── 1. Secrets ────────────────────────────────────────────────────────────
# (étiquette, dictée, ce qui ne doit jamais partir). Valeurs inventées.
FAUX_A = 'sk-' + 'proj-' + 'exemple' * 4
FAUX_B = 'sk-' + 'ant-' + 'exemple' * 4
FAUX_PAIEMENT = 'sk_' + 'test_' + 'FAUX' * 5
FAUSSE_CLE = ('-----' + 'BEGIN OPENSSH PRIVATE KEY' + '-----\n' + 'DONNEESFICTIVES' * 2
              + '\n-----' + 'END OPENSSH PRIVATE KEY' + '-----')
SECRETS = [
    ('openai', 'ma clé est ' + FAUX_A + ' voilà', FAUX_A),
    ('anthropic', 'prends ' + FAUX_B + ' pour tester', FAUX_B),
    ('github', 'le dépôt ' + 'ghp_' + 'X' * 32 + ' ne marche pas', 'ghp_' + 'X' * 32),
    ('google', 'AIzaSyFAKE0123456789abcdefghijklmnopq est refusée', 'AIzaSyFAKE0123456789abcdefghijklmnopq'),
    ('aws', 'AKIAFAKE012345678901 répond 403', 'AKIAFAKE012345678901'),
    ('slack', 'xoxb-EXEMPLE_INVALIDE_TEST est expiré', 'xoxb-EXEMPLE_INVALIDE_TEST'),
    ('stripe', FAUX_PAIEMENT + ' en prod', FAUX_PAIEMENT),
    ('jwt', 'jwt eyJhbGciOiJIUzI1.eyJzdWIiOiJmYWtl.c2lnbmF0dXJlZmFrZQ fin', 'eyJhbGciOiJIUzI1.eyJzdWIiOiJmYWtl.c2lnbmF0dXJlZmFrZQ'),
    ('bearer', 'curl avec Authorization: Bearer FAKEabc123def456ghi789 rend 401', 'FAKEabc123def456ghi789'),
    ('telegram_bot', 'le bot 7123456789:AAHfakeFAKEfake0123456789abcdefghi ne répond plus', '7123456789:AAHfakeFAKEfake0123456789abcdefghi'),
    ('mdp_mots_au_milieu', "le mot de passe du disque c'est Tr0ub4dor&Zx9 garde le", 'Tr0ub4dor&Zx9'),
    ('mdp_virgule', "le mot de passe du disque, c'est Tr0ub4dor&Zx9 garde le", 'Tr0ub4dor&Zx9'),
    ('mdp_phrase_longue', "le mot de passe du wifi de la maison de mes parents c'est Tr0ub4dor&Zx9", 'Tr0ub4dor&Zx9'),
    ('mdp_repete', "le mot de passe est Tr0ub4dor&Zx9 et connecte toi avec Tr0ub4dor&Zx9 ensuite", 'Tr0ub4dor&Zx9'),
    ('mdp_guillemets', 'mot de passe : « cheval pile agrafe » merci', 'cheval pile agrafe'),
    ('env_db_password', 'mon .env contient DB_PASSWORD=Hx7!fakepass ligne 3', 'Hx7!fakepass'),
    ('env_api_key', 'OPENAI_API_KEY=fake0123456789abcdef dans le .env', 'fake0123456789abcdef'),
    ('env_aws_secret', 'AWS_SECRET_ACCESS_KEY=wJalrFAKEK7MDENGbPxRfiCY dans le .env', 'wJalrFAKEK7MDENGbPxRfiCY'),
    ('env_en_bloc', 'voici\n```\nCLIENT_SECRET=Zq81fakeSECRETvalue\n```\n', 'Zq81fakeSECRETvalue'),
    ('url_identifiants', 'la base postgres://admin:S3cretFake9@db.example.invalid:5432/app refuse', 'S3cretFake9'),
    ('url_access_token', 'ouvre https://api.exemple.fr/v1/x?access_token=FAKE0123456789abcdef0123456789abcdef0123456789abcdef0123', 'FAKE0123456789abcdef'),
    ('iban', 'vire sur FR76 3000 6000 0112 3456 7890 189 demain', 'FR76 3000 6000 0112 3456 7890 189'),
    ('carte', 'ma carte 4111 1111 1111 1111 est refusée', '4111 1111 1111 1111'),
    ('carte_expiration', 'ma carte 4111 1111 1111 1111 12/27 est refusée', '4111 1111 1111 1111'),
    ('carte_puis_cvv', 'carte 4111 1111 1111 1111 123 refusée', '4111 1111 1111 1111'),
    ('carte_apres_annee', 'depuis 2026 4111 1111 1111 1111 est refusée', '4111 1111 1111 1111'),
    ('cvv', "le cvv de la carte c'est 737 voilà", '737'),
    ('secu', 'mon numéro de sécu 1 85 05 78 006 084 36 pour le dossier', '1 85 05 78 006 084 36'),
    ('cle_locale', 'clé\n' + FAUSSE_CLE + '\nfin', 'DONNEESFICTIVES' * 2),
    ('cle_pgp', 'clé\n-----BEGIN PGP PRIVATE KEY BLOCK-----\nlQdGBFAKEpgpbody\n-----END PGP PRIVATE KEY BLOCK-----', 'lQdGBFAKEpgpbody'),
]


class T01Secrets(Base):
    pass


def _cas_secret(dictee, secret):
    def test(self):
        r = self.run_(dictee)
        self.assertNotIn(secret, self.envoye(), 'FUITE : secret reçu par le serveur')
        self.assertIn(secret, r['prompt'], 'secret perdu dans le prompt rendu')
    return test


for _n, _d, _s in SECRETS:
    setattr(T01Secrets, 'test_' + _n, _cas_secret(_d, _s))


class T02SecretsAutresEntrees(Base):
    MDP = 'Tr0ub4dor&Zx9'
    DICTEE = "le mot de passe du disque c'est Tr0ub4dor&Zx9 monte le disque"

    def test_version_precedente_sans_le_nom(self):
        self.run_(self.DICTEE, precedente='Monte le disque avec Tr0ub4dor&Zx9 puis vérifie.')
        self.assertNotIn(self.MDP, self.envoye(), 'FUITE par la version précédente')

    def test_refaire_apres_repere_oublie(self):
        self.serveur.scenario = fixe('Monte le disque.')
        premier = self.run_(self.DICTEE)['prompt']
        self.assertIn(self.MDP, premier)
        self.serveur.appels.clear()
        self.run_(self.DICTEE, precedente=premier)
        self.assertNotIn(self.MDP, self.envoye(), 'FUITE au clic « Refaire »')

    def test_refaire_ne_melange_pas_les_secrets(self):
        dictee = "le mot de passe admin est Adm1n!aaa et le mot de passe wifi est W1fi!bbbb"
        precedente = 'Wifi : le mot de passe est W1fi!bbbb. Admin : le mot de passe est Adm1n!aaa .'
        self.serveur.scenario = lambda a: a.repondre('Autrement : ' +
            re.search(r'<version_precedente>\n([\s\S]*?)\n</version_precedente>', a.message).group(1))
        r = self.run_(dictee, precedente=precedente)
        self.assertRegex(r['prompt'], r'Wifi : le mot de passe est W1fi!bbbb', 'les deux mots de passe sont échangés')

    def test_fil_avec_prompt_precedent_envoye(self):
        base = self.base_sqlite([('user', 'Monte le disque.\n\nÀ utiliser tel quel : Tr0ub4dor&Zx9'), ('assistant', 'Fait.')])
        self.run_('ok continue', session='s1', base=base)
        self.assertNotIn(self.MDP, self.envoye(), 'FUITE par le fil au message suivant')

    def test_fil_secret_de_la_dictee_sans_contexte(self):
        base = self.base_sqlite([('assistant', 'Je me connecte avec Tr0ub4dor&Zx9 maintenant.')])
        self.run_(self.DICTEE, session='s1', base=base)
        self.assertNotIn(self.MDP, self.envoye())

    def test_fil_secret_formate(self):
        base = self.base_sqlite([('user', 'clé ' + FAUX_A), ('assistant', 'noté')])
        self.run_('ok', session='s1', base=base)
        self.assertNotIn(FAUX_A, self.envoye())


class T03FauxPositifs(Base):
    pass


NORMALES = {
    'secret_de_vie': "le secret c'est de commencer tôt, 3 fois par semaine",
    'telephone': 'appelle le 06 12 34 56 78 ou le +33 6 98 76 54 32',
    'prix': 'ça coûte 1 299,99 € au lieu de 1 499 € soit 13 % de moins',
    'dates': 'du 30/12/2026 au 2027-01-15 à 14h30',
    'siret': 'le SIRET du client est 732 829 320 00074 mets le sur la facture',
    'siret_colle': 'SIRET 73282932000074 sur la facture',
    'code_postal': 'mon code postal est 33000 à Bordeaux',
    'code_erreur': "le code d'erreur est 5030 au démarrage",
    'token_nombre': 'mets max token 4096 dans la config',
    'mdp_perdu': "j'ai perdu le mot de passe du wifi, tu fais quoi ?",
    'mdp_regle': 'le mot de passe est trop court, impose 8 caractères',
    'ponctuation': "regarde les fichiers .js, .css et .html",
}


def _cas_normal(phrase):
    def test(self):
        self.assertEqual(texte.voiler(phrase), phrase, 'masqué à tort')
    return test


for _n, _p in NORMALES.items():
    setattr(T03FauxPositifs, 'test_' + _n, _cas_normal(_p))


# ─── 2. Blocs, pièces, liens ───────────────────────────────────────────────
BLOC = '```python\nx = "a — b"\n\tprint( x )  \n\n\n\n# **gras** <think>non</think>\n```'
PIECE = '@file:`/demo/Mes Docs/é — rapport.pdf`'
LIEN = 'https://exemple.fr/p?' + 'a=%20&b=[1]&' * 12 + 'z=fin#ancre'
EXACTS = f'Regarde {PIECE} puis\n{BLOC}\net compare avec {LIEN} merci'


class T04Exact(Base):
    def verifier(self, sortie_modele):
        self.serveur.scenario = sortie_modele
        p = self.run_(EXACTS)['prompt']
        for nom, c in (('bloc', BLOC), ('pièce', PIECE), ('lien', LIEN)):
            self.assertEqual(p.count(c), 1, f'{nom} présent {p.count(c)} fois')
        self.assertNotRegex(p, r'(?i)[⟦\[【]\s*(bloc|pi[eè]ce|lien|secret)[ _-]?\d+\s*[⟧\]】]', 'repère resté dans le prompt')
        return p

    def test_modele_obeissant(self):
        self.verifier(parfait)

    def test_modele_oublie(self):
        self.verifier(fixe('Compare les deux.'))

    def test_modele_repete(self):
        self.verifier(lambda a: a.repondre(' puis '.join(reperes(a) * 3)))

    def test_modele_invente(self):
        self.verifier(lambda a: a.repondre('Voir ' + ' '.join(reperes(a)) + ' et ⟦BLOC9⟧ ⟦SECRET4⟧'))

    def test_contenus_jamais_envoyes(self):
        self.run_(EXACTS)
        self.assertNotIn(LIEN[-30:], self.envoye())
        self.assertNotIn('\tprint( x )  \n', self.envoye())


def _cas_deforme(forme):
    def test(self):
        self.verifier(lambda a: a.repondre('Voir ' + ' et '.join(
            forme(*re.fullmatch(r'⟦([A-Z]+)(\d+)⟧', r).groups()) for r in reperes(a))))
    return test


for _n, _f in {'espaces': lambda g, n: f'⟦ {g} {n} ⟧', 'crochets': lambda g, n: f'[{g}{n}]',
               'accent_grave': lambda g, n: f'`⟦{g}{n}⟧`', 'minuscules': lambda g, n: f'⟦{g.lower()}{n}⟧',
               'francise': lambda g, n: f"⟦{'PIÈCE' if g == 'PIECE' else g.title()}{n}⟧"}.items():
    setattr(T04Exact, 'test_modele_deforme_' + _n, _cas_deforme(_f))


class T05ReperesDansLaDictee(Base):
    def test_litteral_secret_dans_la_dictee(self):
        d = 'le mot ⟦SECRET1⟧ apparaît dans mon prompt, corrige ça'
        self.assertIn('⟦SECRET1⟧', self.run_(d)['prompt'])

    def test_litteral_dans_un_bloc(self):
        bloc = '```\nmotif = "⟦LIEN7⟧"\n```'
        self.assertIn(bloc, self.run_('corrige\n' + bloc)['prompt'])

    def test_litteral_dans_un_bloc_avec_secret(self):
        bloc = '```\nmotif = "⟦SECRET1⟧"\n```'
        p = self.run_(bloc + "\nle mot de passe est Tr0ub4dor&Zx9")['prompt']
        self.assertIn(bloc, p, 'le mot de passe est injecté dans le bloc de code')

    def test_secret_court_oublie_mais_present_par_hasard(self):
        self.serveur.scenario = fixe('Avant fin 2026, change le digicode.')
        p = self.run_("le code du portail c'est 2026 change le")['prompt']
        self.assertIn('À utiliser tel quel : 2026', p, 'le code est perdu')

    def test_secret_sans_point_final(self):
        self.serveur.scenario = lambda a: a.repondre(f'Utilise {reperes(a)[0]}.')
        p = self.run_("le mot de passe est Tr0ub4dor9. Ensuite redémarre.")['prompt']
        self.assertNotIn('Tr0ub4dor9..', p, 'le point de la phrase est pris dans le mot de passe')

    def test_piece_avec_lignes_oubliee(self):
        self.serveur.scenario = fixe('Corrige.')
        ref = '@file:`a b.py`:10-20'
        self.assertIn(ref, self.run_('corrige ' + ref)['prompt'])

    def test_refs_hermes_git_diff_staged(self):
        self.serveur.scenario = fixe('Relis.')
        p = self.run_('relis @git:3 puis @diff et @staged')['prompt']
        for r in ('@git:3', '@diff', '@staged'):
            self.assertIn(r, p)

    def test_apostrophes_ouvertes_ne_cachent_pas_la_suite(self):
        self.run_('mets trois accents ``` autour du code. Et surtout ne supprime rien avant sauvegarde.\n'
                  'a\nb\nc\nd\ne\nf\ng\nPublie jamais le résultat.')
        self.assertIn('Publie jamais', self.envoye(), 'la fin de la dictée est invisible pour le modèle')


# ─── 3. Nettoyage ──────────────────────────────────────────────────────────
class T06Nettoyage(Base):
    def net(self, s, o=''):
        return texte.nettoyer(s, o)

    def test_think(self):
        self.assertEqual(self.net('<think>hum\nbof</think>\nFais X.'), 'Fais X.')

    def test_think_sans_ouverture(self):
        self.assertEqual(self.net('hum, je réfléchis</think>\n\nFais X.'), 'Fais X.')

    def test_bloc_autour(self):
        self.assertEqual(self.net('```text\nFais X.\n```'), 'Fais X.')

    def test_voici(self):
        self.assertEqual(self.net('Voici le prompt :\n\nFais X.'), 'Fais X.')

    def test_voici_en_gras(self):
        self.assertEqual(self.net('**Voici le prompt :**\n\nFais X.'), 'Fais X.')

    def test_voici_sur_la_meme_ligne(self):
        self.assertEqual(self.net('Voici le prompt : Fais X.'), 'Fais X.')

    def test_gras_titres_tirets(self):
        self.assertEqual(self.net('## Objectif\n**Fais** X — vite.'), 'Objectif\nFais X, vite.')

    def test_dictee_avec_decor_intact(self):
        s = '# Titre\nMets **ceci** — là'
        self.assertEqual(self.net(s, s), s)

    def test_virgule_point_env(self):
        s = 'Touche aux fichiers .js, .css, .env et au :hover, !important'
        self.assertEqual(self.net(s, 'les fichiers js'), s)

    def test_voici_de_la_personne(self):
        d = "voici l'erreur que me donne le serveur de Marc : timeout"
        s = "Voici l'erreur que me donne le serveur de Marc :\ntimeout. Corrige."
        self.assertEqual(self.net(s, d), s)

    def test_balises_html_de_la_dictee(self):
        d = 'ajoute <source src="a.mp4"> et un <filter id="f"> dans <prompt>'
        self.assertEqual(self.net(d, d), d)

    def test_balise_think_de_la_dictee(self):
        d = 'mon filtre doit retirer <think>ceci</think> du flux'
        self.assertEqual(self.net(d, d), d)

    def test_guillemets_aux_deux_bouts(self):
        s = '« Soldes » doit remplacer « Promo »'
        self.assertEqual(self.net(s, 'remplace Promo par Soldes'), s)

    def test_guillemets_autour_de_tout(self):
        self.assertEqual(self.net('"Fais X."'), 'Fais X.')


# ─── 4. Corrections orales et éléments disparus ────────────────────────────
class T07Disparus(Base):
    def test_derniere_valeur_oubliee_est_signalee(self):
        s = 'prévois 15 tables, non, 21 tables pour Lison et 66 places, surtout pas moins.'
        self.assertEqual(controle.disparus(s, 'Il faut 15 tables.'), ['21', 'Lison', '66'])
        self.assertEqual(controle.disparus(s, 'Pour Lison, 21 tables et 66 places.'), [])

    def test_correction_garde_le_dernier_nom(self):
        self.assertEqual(controle.disparus('pour Victor, non, pour Mélanie', 'Pour Victor.'), ['Mélanie'])

    def test_extraits_prives_ne_quittent_pas_la_machine(self):
        for src,prive in [('mot de passe : FigurineTest', 'FigurineTest'),('https://exemple.invalid/a?signature=Z9','Z9'),('iban fr0000000000000000000000000','fr0000000000000000000000000')]:
            msg, rep = texte.abriter(src)
            self.assertNotIn(prive, msg)
            self.assertNotIn(prive, texte.voiler(src))
            self.assertEqual(texte.remettre(msg,rep),src)

    def test_correction_silencieuse(self):
        self.assertEqual(controle.disparus('rendez-vous à 14 h, non pardon 15 h', 'Note le rendez-vous à 15 h.'), [])

    def test_montant_perdu_signale(self):
        self.assertEqual(controle.disparus('mon budget est de 450 euros pour Lina', 'Prépare un budget pour Lina.'), ['450 euros'])

    def test_nom_perdu_dans_une_negation(self):
        self.assertEqual(controle.disparus("n'envoie pas le devis à Karim", "N'envoie pas le devis."), ['Karim'])

    def test_milliers_pas_bruyant(self):
        self.assertEqual(controle.disparus('un budget de 1 500 € maximum', 'Budget : 1500 € maximum.'), [])

    def test_tous_les_lots_absents(self):
        self.assertEqual(controle.disparus(' '.join(f'lot {n}' for n in range(10, 30)), 'rien'), [str(n) for n in range(10, 30)])

    def test_dernier_nom_apres_cinq_chiffres(self):
        phrase = 'il faut 12 tables, 45 chaises, 8 nappes, 300 verres et 17 lampes pour Karim'
        self.assertEqual(controle.disparus(phrase, 'Prépare le matériel.'), ['12', '45', '8', '300', '17', 'Karim'])
        self.assertEqual(controle.disparus(phrase, phrase), [])

    def test_absents_uniques_et_ordonnes(self):
        self.assertEqual(controle.disparus('pour Nadia et Karim, 12 tables, 45 chaises et 12 lots pour Karim', 'Prépare le matériel.'), ['Nadia', 'Karim', '12', '45'])


# ─── 5. Moteurs ────────────────────────────────────────────────────────────
class T08Moteurs(Base):
    def modeles(self):
        return [a.modele for a in self.serveur.appels]

    def rpc(self, jeton, dictee='salut'):
        return self.plugin().rpc['ameliorer']({'texte': dictee, 'jeton': jeton})

    def test_un_seul_moteur_un_seul_fournisseur(self):
        vrais = self._anciens[1]
        self.assertEqual([(m.service, m.modele, m.effort) for m in vrais], [('commandcode', 'deepseek/deepseek-v4.1-flash', 'high')])
        self.assertTrue(self._anciens[0].startswith('https://api.commandcode.ai/provider/'))
        code = ''.join(p.read_text('utf-8') for p in PAQUET.glob('*.py')) + (PAQUET / 'desktop/plugin.js').read_text('utf-8')
        self.assertEqual(re.findall(r'(?i)anthropic|claude|openai\.com|chatgpt|gpt-|gemini|antigravity|kimi|opencode|subprocess|1\.1\.1\.1', code), [])
        self.assertEqual(set(re.findall(r'https?://[\w.-]+', ''.join(p.read_text('utf-8') for p in PAQUET.glob('*.py')))), {'https://api.commandcode.ai'})

    def test_un_clic_un_appel_sans_outil(self):
        r = self.run_('salut')
        corps = self.serveur.appels[0].corps
        self.assertEqual((len(self.serveur.appels), corps['reasoning_effort'], len(corps['messages'])), (1, 'high', 2))
        self.assertFalse({'tools', 'functions', 'tool_choice'} & set(corps))
        self.assertEqual(corps['messages'][0]['content'], (PAQUET / 'methode.txt').read_text('utf-8').strip())
        self.assertEqual((r['version'], r['revision'], r['mode'], r['effort']), (1, '1.3.0', 'fusion', 'high'))

    def test_lent_ne_lance_rien_en_parallele(self):
        def s(a):
            a.entetes()
            for _ in range(20):
                a.evenement(reasoning_content='…')
                time.sleep(0.05)
            a.evenement('Fini.', fin='stop')
            a.terminer()
        self.serveur.scenario = s
        self.assertEqual(self.run_('salut', moteurs=(M('commandcode', 'm1', 'Un', silence=0.6), M('commandcode', 'm2', 'Deux')))['prompt'], 'Fini.')
        self.assertEqual(self.modeles(), ['m1'])

    def test_muet_abandonne_et_raccroche(self):
        self.serveur.scenario = lambda a: self.lache.wait(10)
        t = time.monotonic()
        with self.assertRaises(moteur.Echec) as e:
            self.run_('salut', moteurs=(M('commandcode', 'm1', 'Un', silence=0.3),))
        self.assertEqual(e.exception.code, 'delai')
        self.assertLess(time.monotonic() - t, 2)
        self.assertEqual(len(self.serveur.appels), 1)

    def test_liste_fournie_suivie_dans_l_ordre(self):
        self.serveur.scenario = lambda a: a.refuser(500) if a.modele == 'm1' else a.repondre('Second.')
        r = self.run_('salut', moteurs=[M('commandcode', 'm1', 'Un'), M('commandcode', 'm2', 'Deux')])
        self.assertEqual((r['modele'], self.modeles()), ('m2', ['m1', 'm2']))

    def test_service_inconnu_refuse(self):
        with self.assertRaises(moteur.Echec) as e:
            self.run_('salut', moteurs=[M('ailleurs', 'x', 'X')])
        self.assertEqual((e.exception.code, self.serveur.appels), ('absent', []))

    def panne(self, statut, message='panne'):
        """La première demande échoue, la suivante aboutirait."""
        self.serveur.scenario = lambda a: a.refuser(statut, message) if len(self.serveur.appels) == 1 else a.repondre('Reprise.')

    def test_panne_passagere_une_seule_reprise(self):
        for i, (statut, message) in enumerate(((429, 'x'), (500, 'x'), (503, 'insufficient system resources, retry later'))):
            self.serveur.appels.clear()
            self.panne(statut, message)
            self.assertEqual(self.rpc(f'jeton-passager-{i}')['prompt'], 'Reprise.')
            self.assertEqual(len(self.serveur.appels), 2)

    def test_panne_qui_dure_deux_appels_au_plus(self):
        self.serveur.scenario = lambda a: a.refuser(500)
        self.assertEqual(self.rpc('jeton-dure-1')['code'], 'service')
        self.assertEqual(len(self.serveur.appels), 2)

    def test_quota_et_cle_ne_reessaient_pas(self):
        for i, (statut, message, code) in enumerate(((402, 'x', 'quota'), (429, 'Weekly usage limit reached. Resets in 3h.', 'quota'), (401, 'x', 'cle'), (404, 'x', 'modele'))):
            self.serveur.appels.clear()
            self.panne(statut, message)
            r = self.rpc(f'jeton-ferme-{i}')
            self.assertEqual((r['ok'], r['code'], len(self.serveur.appels)), (False, code, 1))

    def test_quota_puis_forfait_revenu(self):
        self.panne(402, 'usage limit reached, resets in 3h.')
        self.assertEqual(self.rpc('jeton-epuise-1')['code'], 'quota')
        self.assertTrue(self.rpc('jeton-revenu-1')['ok'])

    def test_reponse_trop_longue_ne_repaie_pas(self):
        self.serveur.scenario = lambda a: a.repondre('début', fin='length')
        r = self.rpc('jeton-long-0')
        self.assertEqual((r['code'], len(self.serveur.appels)), ('long_rendu', 1))

    def tronque(self, comment):
        def s(a):
            if len(self.serveur.appels) > 1:
                return a.repondre('Prompt complet et entier.')
            comment(a)
        self.serveur.scenario = s
        r = self.run_('salut')
        self.assertEqual(r['prompt'], 'Prompt complet et entier.', 'un prompt TRONQUÉ est rendu comme bon')

    def moitie(self, a, chunked=True):
        a.entetes(chunked=chunked)
        a.evenement('Supprime les fichiers sauf')

    def test_coupe_brutale(self):
        self.tronque(lambda a: (self.moitie(a), a.couper()))

    def test_coupe_connexion_fermee_sans_finish(self):
        self.tronque(lambda a: self.moitie(a, chunked=False))

    def test_fin_propre_sans_finish(self):
        self.tronque(lambda a: (self.moitie(a), a.terminer()))

    def test_done_sans_finish(self):
        self.tronque(lambda a: (self.moitie(a), a.brut('data: [DONE]\n\n'), a.terminer()))

    def test_finish_content_filter(self):
        self.tronque(lambda a: a.repondre('Supprime les fichiers sauf', fin='content_filter'))

    def test_finish_insufficient_system_resource(self):
        self.tronque(lambda a: a.repondre('Supprime les fichiers sauf', fin='insufficient_system_resource'))

    def test_json_casse(self):
        self.tronque(lambda a: (self.moitie(a), a.brut('data: {"choices":[\n\n'), a.terminer()))

    def test_erreur_dans_le_flux(self):
        self.tronque(lambda a: (self.moitie(a), a.brut('data: {"error":{"message":"boom"}}\n\n'), a.terminer()))

    def test_reponse_vide(self):
        self.tronque(lambda a: a.repondre(''))

    def test_tout_en_panne(self):
        self.serveur.scenario = lambda a: a.refuser(500)
        r = self.plugin().rpc['ameliorer']({'texte': 'salut', 'jeton': 'jeton-panne-1'})
        self.assertEqual((r['ok'], r['code']), (False, 'service'))
        self.assertIn('Command Code', r['message'])

    def test_quota_dit_le_retour(self):
        self.serveur.scenario = lambda a: a.refuser(402, 'usage limit reached, resets in 3h 20m.')
        r = self.plugin().rpc['ameliorer']({'texte': 'salut', 'jeton': 'jeton-quota-1'})
        self.assertIn('retour dans 3h 20m', r['message'])

    def test_tout_coupe_message_juste(self):
        self.serveur.scenario = lambda a: a.repondre('début', fin='length')
        r = self.plugin().rpc['ameliorer']({'texte': 'salut', 'jeton': 'jeton-long-1'})
        self.assertNotIn('ne répond pas', r['message'], 'Command Code a répondu : le message ment')

    def test_hors_ligne(self):
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        moteur.COMMANDCODE = f'http://127.0.0.1:{s.getsockname()[1]}/v1'
        s.close()
        r = self.rpc('jeton-reseau-1')
        self.assertEqual(r['code'], 'reseau')
        self.assertIn('Internet', r['message'])

    def test_sans_cle(self):
        cle = os.environ.pop('COMMANDCODE_API_KEY')
        try:
            self.assertEqual(self.rpc('jeton-cle-1')['code'], 'cle')
            self.assertEqual(self.plugin().rpc['etat']({}), {'ok': True, 'version': 1, 'revision': '1.3.0', 'mode': 'fusion', 'optimiseur':'2.19.4',
                                                             'commandcode': False, 'fournisseur': 'commandcode', 'modele': 'm1', 'effort': 'high'})
            self.assertEqual(self.serveur.appels, [])
        finally:
            os.environ['COMMANDCODE_API_KEY'] = cle
        self.assertTrue(self.plugin().rpc['etat']({})['commandcode'])


# ─── 6. Annulation ─────────────────────────────────────────────────────────
def attendre(predicat, secondes=3):
    fin = time.monotonic() + secondes
    while time.monotonic() < fin:
        if predicat():
            return True
        time.sleep(0.02)
    return False


class T09Annulation(Base):
    def lancer(self, jeton):
        ctx, sortie = self.plugin(), {}
        t = threading.Thread(target=lambda: sortie.update(ctx.rpc['ameliorer']({'texte': 'salut', 'jeton': jeton})))
        t.start()
        return ctx, sortie, t

    def test_flux_arrete(self):
        self.serveur.scenario = lambda a: a.couler_sans_fin()
        ctx, sortie, t = self.lancer('jeton-annule-1')
        self.assertTrue(attendre(lambda: self.serveur.appels))
        time.sleep(0.2)
        self.assertTrue(ctx.rpc['annuler']({'jeton': 'jeton-annule-1'})['ok'])
        t.join(3)
        self.assertEqual(sortie.get('code'), 'annule')
        self.assertTrue(self.serveur.appels[0].coupe.wait(2), 'le flux continue après annulation')

    def test_annuler_pendant_la_pause_ne_relance_pas(self):
        moteur.PAUSE = 5
        self.serveur.scenario = lambda a: a.refuser(500)
        ctx, sortie, t = self.lancer('jeton-annule-2')
        self.assertTrue(attendre(lambda: self.serveur.appels))
        time.sleep(0.1)
        ctx.rpc['annuler']({'jeton': 'jeton-annule-2'})
        t.join(2)
        self.assertEqual((sortie.get('code'), len(self.serveur.appels)), ('annule', 1))


# ─── 7. Jetons ─────────────────────────────────────────────────────────────
class T10Jetons(Base):
    def en_parallele(self, demandes):
        ctx, sorties = self.plugin(), [None] * len(demandes)

        def un(i, d):
            sorties[i] = ctx.rpc['ameliorer'](d)
        fils = [threading.Thread(target=un, args=(i, d)) for i, d in enumerate(demandes)]
        [f.start() for f in fils]
        [f.join(10) for f in fils]
        return sorties

    def test_meme_jeton_un_seul_appel(self):
        self.serveur.scenario = lambda a: (time.sleep(0.3), parfait(a))
        r = self.en_parallele([{'texte': 'salut', 'jeton': 'jeton-double-1'}] * 4)
        self.assertEqual(len(self.serveur.appels), 1)
        self.assertTrue(all(x == r[0] and x['ok'] for x in r))

    def test_jetons_differents_pas_de_melange(self):
        r = self.en_parallele([{'texte': f'dossier numéro{i}', 'jeton': f'jeton-para-{i}'} for i in range(10)])
        for i, x in enumerate(r):
            self.assertIn(f'numéro{i}', x['prompt'])

    def test_memoire_bornee(self):
        self.en_parallele([{'texte': 'x', 'jeton': f'jeton-mem-{i:03}'} for i in range(60)])
        self.assertLessEqual(len(A._TRAVAUX), 24)

    def test_jeton_ou_texte_invalide(self):
        rpc = self.plugin().rpc['ameliorer']
        self.assertEqual(rpc({'texte': 'x', 'jeton': '../etc'})['code'], 'interne')
        self.assertEqual(rpc({'texte': '  ', 'jeton': 'jeton-vide-1'})['code'], 'texte')
        self.assertEqual(rpc({'texte': 'x' * 60001, 'jeton': 'jeton-gros-1'})['code'], 'long')
        self.assertEqual(self.serveur.appels, [])


# ─── 8. Fil récent ─────────────────────────────────────────────────────────
class T11Fil(Base):
    def test_ordre_et_automatiques(self):
        base = self.base_sqlite([
            ('user', 'un'), ('assistant', 'R1'), ('user', '[System note: x]'), ('user', 'deux'), ('assistant', 'R2'),
            ('user', '[IMPORTANT: cron] bidule'), ('user', '<memory-context>z'), ('user', '[Wed 2026-12-30 10:00 CET] trois'),
            ('assistant', 'R3\n<memory-context>\ncaché')])
        fil = A.fil_recent('s1', base)
        self.assertEqual(re.findall(r'(?m)^\[l’\w+\] (.*)$', fil), ['un', 'R1', 'deux', 'R2', 'trois', 'R3'])
        self.assertNotIn('caché', fil)
        self.assertNotIn('bidule', fil)

    def test_parties_multiples(self):
        c = '\x00json:' + json.dumps([{'type': 'text', 'text': 'regarde'}, {'type': 'image_url', 'image_url': {'url': 'data:AAA'}},
                                      {'type': 'text', 'text': 'ça'}])
        fil = A.fil_recent('s1', self.base_sqlite([('user', c), ('assistant', '\x00json:{cassé')]))
        self.assertEqual(fil, '[l’utilisateur] regarde\nça')

    def test_absents(self):
        base = self.base_sqlite([('user', 'un')])
        for s, b in ((None, base), ('inconnue', base), ('s1', BAC / 'pas-la.db'), ("s1' or '1'='1", base)):
            self.assertEqual(A.fil_recent(s, b), '')

    def test_base_verrouillee(self):
        base = self.base_sqlite([('user', 'un')])
        lien = sqlite3.connect(base)
        lien.execute('begin exclusive')
        try:
            t = time.monotonic()
            self.assertEqual(A.fil_recent('s1', base), '')
            self.assertLess(time.monotonic() - t, 3)
        finally:
            lien.close()

    def test_long_message_raccourci(self):
        fil = A.fil_recent('s1', self.base_sqlite([('user', 'a ' * 5000), ('assistant', 'b ' * 5000)]))
        self.assertLess(len(fil), 3200)


# ─── 9. Tailles et commandes ───────────────────────────────────────────────
class T12Tailles(Base):
    def test_un_mot(self):
        self.serveur.scenario = fixe('Continue.')
        r = self.run_('continue')
        self.assertEqual((r['prompt'], r['intact']), ('continue', True), 'mêmes mots : le champ ne bouge pas')
        self.assertIn('60 mots au plus', self.envoye())

    def test_60000_caracteres_resume_garde_la_dictee(self):
        d = ('il faut ranger le dossier numéro 7 avant lundi ' * 1300)[:59980] + ' FIN-UNIQUE'
        self.serveur.scenario = fixe('résumé ' * 2000)
        p = self.run_(d)['prompt']
        self.assertIn(d.strip(), p)
        self.assertIn('FIN-UNIQUE', self.envoye())

    def test_goal(self):
        r = self.run_('/goal range mes photos')
        self.assertTrue(r['prompt'].startswith('/goal Fais ceci'))
        self.assertNotIn('/goal', self.envoye())

    def test_commande_trop_longue_rien_de_perdu(self):
        d = 'a ' * 30100 + 'NE-SURTOUT-RIEN-SUPPRIMER'
        ctx = self.plugin()
        sortie = ctx.commandes['ameliorer'](d, session_id='s', session_key='k')
        recu = sortie + ''.join(c for c, _ in ctx.injectes)
        self.assertTrue('NE-SURTOUT-RIEN-SUPPRIMER' in recu, 'fin de la demande coupée en silence')


# ─── 10. Journal ───────────────────────────────────────────────────────────
class T13Journal(Base):
    def test_aucun_texte_dicte(self):
        ctx = self.plugin()
        d = "zorglub confidentiel, le mot de passe est Tr0ub4dor&Zx9"
        ctx.rpc['ameliorer']({'texte': d, 'jeton': 'jeton-journal-1'})
        ctx.commandes['ameliorer'](d, session_key='k')
        self.serveur.scenario = lambda a: a.refuser(500, 'zorglub')
        ctx.rpc['ameliorer']({'texte': d, 'jeton': 'jeton-journal-2'})
        self.assertTrue(attendre(lambda: journal().count('\n') >= 3))
        for interdit in ('zorglub', 'Tr0ub4dor', 'confidentiel', 'cle-factice'):
            self.assertNotIn(interdit, journal())


# ─── 11. /ameliorer : rendu à la personne, jamais confié au chat ────────────
DEMANDE = 'range mes factures de Dupont'


class T14Commande(Base):
    def lancer(self, demande=DEMANDE):
        ctx = self.plugin()
        sortie = ctx.commandes['ameliorer'](demande, session_id='s', session_key='k')
        self.assertEqual(ctx.injectes, [], 'du texte est parti dans la conversation')
        return sortie

    def test_rendue_sans_envoi(self):
        sortie = self.lancer()
        self.assertTrue(sortie.endswith('\n\nFais ceci : ' + DEMANDE), sortie)
        self.assertIn('pas envoyé', sortie)

    def test_code_sans_injection(self):
        self.assertNotIn('inject_message', (PAQUET / '__init__.py').read_text('utf-8'))

    def test_panne(self):
        self.serveur.scenario = lambda a: a.refuser(500)
        sortie = self.lancer()
        self.assertTrue(sortie.endswith('\n\n' + DEMANDE))
        self.assertIn('Rien n’est parti', sortie)

    def test_erreur_interne(self):
        ancien, A.disparus = A.disparus, lambda *a: 1 / 0
        try:
            self.assertIn(DEMANDE, self.lancer())
        finally:
            A.disparus = ancien

    def test_journal_abime(self):
        f = BAC / 'maison/plugin-data' / A.ID / 'journal.jsonl'
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b'\xff\xfe cass\xe9\n')
        try:
            self.assertIn('✨', self.lancer())
        finally:
            f.unlink()

    def test_vide(self):
        self.assertIn('/ameliorer', self.lancer('  '))

    def test_doutes_dits(self):
        self.serveur.scenario = fixe('Range mes factures.')
        self.assertIn('« Dupont »', self.lancer())


# ─── 12. La fusion : angles morts dans le texte, un seul appel ──────────────
ATELIER = ("Bon alors pour l'atelier de samedi il me faut un planning, on est 14, enfin non, 16. J'ai que six tours, euh, et il faut que "
           "tout le monde ait tourné au moins une fois. À midi faut que les pièces soient sur l'étagère. Publie rien, je veux le voir avant.")
AVANT = 'Fais le planning de l’atelier de samedi : 16 personnes, six tours, chacun passe au moins une fois.'
APRES = 'Les pièces sont sur l’étagère à midi. Ne publie rien, je veux le voir avant.'
PIEGE = 'Cale le dernier passage pour que sa pièce ait le temps de rejoindre l’étagère.'


def ajout(texte=PIEGE, ancre="les pièces soient sur l'étagère", quoi='piege'):
    return f'<ajout quoi="{quoi}" ancre="{ancre}">{texte}</ajout>'


def rendu(milieu=None, avant=AVANT, apres=APRES):
    return f'<demande>\n{avant} {ajout() if milieu is None else milieu} {apres}\n</demande>'


class T15Fusion(Base):
    def fusion(self, sortie, dictee=ATELIER, **k):
        self.serveur.scenario = sortie if callable(sortie) else fixe(sortie)
        return self.run_(dictee, **k)

    def test_angle_mort_dans_la_phrase_utile_en_un_appel(self):
        r = self.fusion(rendu())
        self.assertEqual(r['prompt'], f'{AVANT} {PIEGE} {APRES}')
        self.assertEqual((r['angles'], r['rejets'], len(self.serveur.appels)), ([{'quoi': 'piege', 'texte': PIEGE}], [], 1))
        self.assertEqual((r['a_verifier'], r['revenus'], r['ajoutes']), ([], [], []))
        self.assertFalse({'angle', 'point', 'angle_a_la_demande'} & set(r))

    def test_consigne_invalide_retiree_seule(self):
        for texte, raison in (('Prévois 25 minutes par passage.', 'nombre'), ('Prévois vingt-cinq minutes par passage.', 'nombre'),
                              ('Refais le tour, puis envoie le planning au groupe.', 'action'), ('Publie-le sur la porte.', 'action'),
                              ('mot ' * 61, 'long'), ('Ouvre @plan avant de placer les gens.', 'repere'), ('Affiche-le dans Trello pour les autres.', 'nom'),
                              ('Relis tout avant la fin.', 'creux'), ('Dis-moi si un horaire te gêne.', 'question'),
                              ('Termine le message par une relance ferme.', 'force'), ('Fais répondre chacun par oui ou non.', 'force')):
            r = self.fusion(rendu(ajout(texte)))
            self.assertEqual((r['prompt'], r['rejets'], r['angles']), (f'{AVANT} {APRES}', ['piege:' + raison], []), texte)

    def test_engagement_decide_par_le_modele(self):
        for ajout_lu in ('L’action principale engage sur un créneau précis.', 'Le membre doit s’engager à venir.',
                          'Un clic vaut acceptation.', 'Je garantis la livraison.', 'La demande oblige le client à accepter.'):
            self.assertTrue(controle.engagement_ajoute(ajout_lu, 'Propose un horaire.'), ajout_lu)
            self.assertEqual(self.fusion(rendu(ajout(ajout_lu)))['rejets'], ['piege:engagement'])

    def test_pas_de_confusion_avec_un_refus(self):
        for exemple in ('Cela ne vous engage à rien.', 'Propose sans t’engager à acheter.', 'Cela ne vaut pas accord.',
                        'La confirmation ne vaut pas engagement.', 'Analyse le taux d’engagement.', 'Engage la discussion.',
                        'Une demande n’engage à rien.', 'Engage un graphiste pour le dessin.'):
            self.assertFalse(controle.engagement_ajoute(exemple, 'Explique le parcours.'), exemple)
        self.assertTrue(controle.engagement_ajoute('Je garantis la livraison.', 'Ne promets rien.'))
        self.assertTrue(controle.engagement_ajoute('Un clic vaut acceptation.', 'Je garantis la livraison.'))
        self.assertFalse(controle.engagement_ajoute('Je garantis la livraison.', 'Je garantis la livraison.'))

    def test_engagement_hors_balise_ne_passe_pas(self):
        ajout_lu = 'Propose ce tarif. Un clic vaut acceptation.'
        self.assertEqual(A._defaut(fusion.Rendu(ajout_lu), 'Donne les tarifs.', ''), 'engagement')
        self.assertEqual(A._defaut(fusion.Rendu('Propose ce tarif sans promettre de date.'), 'Donne les tarifs.', ''), '')

    def test_conserver_les_autres_precisions_utiles(self):
        r = self.fusion(rendu(ajout('Un clic vaut engagement.') + ' ' + ajout(PIEGE)))
        self.assertEqual(r['rejets'], ['piege:engagement'])
        self.assertIn(PIEGE, r['prompt'])
        self.assertNotIn('vaut engagement', r['prompt'])

    def test_sujet_repris_sans_le_deviner(self):
        self.assertEqual(controle.resserrer('Je cherche un cours pour débuter.', 'Je voudrais suivre un cours de céramique.'), 'Je cherche un cours de céramique pour débuter.')
        self.assertEqual(controle.resserrer('Un partenaire de son niveau.', 'Une page pour trouver un partenaire de badminton.'), 'Un partenaire de badminton de son niveau.')

    def test_pas_de_restitution_si_choix_abandonne(self):
        for original in ('Je veux suivre un cours de peinture, non, de musique.', 'Je veux suivre un cours de peinture ou de sculpture.', 'Je ne cherche pas un cours de yoga.'):
            self.assertEqual(controle.resserrer('Cherche un cours.',original), 'Cherche un cours.')

    def test_proposition_de_publication_contraire_au_refus(self):
        src = 'Je veux en discuter, ne publie rien.'
        self.assertEqual(controle.resserrer('Regarde les options. Si personne ne répond, propose-lui de publier sa demande. Ne publie rien.',src),'Regarde les options. Ne publie rien.')
        self.assertEqual(controle.resserrer('On discute. Propose de partager le projet.', 'Sans partager le projet.'), 'On discute.')

    def test_ne_pas_retirer_une_demande_conditionnelle(self):
        dit = 'Propose de publier le résultat. Ne publie rien.'
        self.assertEqual(controle.resserrer(dit,dit),dit)
        self.assertEqual(controle.resserrer('Ne propose pas de publier la liste.', 'Ne publie rien.'),'Ne propose pas de publier la liste.')
        self.assertEqual(controle.resserrer('« Propose de publier la liste. »', 'Ne publie rien.'),'« Propose de publier la liste. »')

    def test_limite_des_sources_omise(self):
        perte = 'Ce qu’on a dans le dossier sur les joueurs, c’est tout ce qu’on a, donc pas de promesses inventées.'
        x = 'Construis le premier écran. '+perte+' Pas de code.'
        y = 'Reprends l’accueil.\n\nReste sur la maquette.'
        rep = controle.resserrer(y, x)
        self.assertEqual(rep, 'Reprends l’accueil.\n\n'+perte+'\n\nReste sur la maquette.')
        self.assertEqual(controle.resserrer(rep, x),rep)

    def test_refus_sans_ajout_ni_invention(self):
        x = 'Pars seulement des sources du dossier, n’invente rien.'
        y = 'Limite-toi aux pièces jointes, sans inventer de nouvelle offre.'
        self.assertEqual(controle.resserrer(y, x),y)
        self.assertEqual(controle.resserrer('Résume les prix.',x),'Résume les prix.\n\n'+x)

    def test_exception_de_source_et_citation(self):
        for src in ('Relis ceci : « Le code est ici. Selon le dossier, n’invente rien. »',
                    'Dans ce dossier, n’invente rien. Finalement, invente un exemple.',
                    'Pour le dossier, n’invente rien et publie le bilan.',
                    'Une fausse promesse pourrait paraître inventée. Lis le tableau.'):
            self.assertEqual(controle.resserrer('Donne une proposition.',src),'Donne une proposition.',src)

    def test_titre_cite_ne_cache_pas_le_sujet(self):
        for titre in ('« Match »', '“Match”', '"Match"', '`Match`'):
            y = 'Reprends '+titre+' pour trouver un partenaire de son niveau.'
            x = 'Je veux trouver un partenaire de squash.'
            self.assertEqual(controle.resserrer(y,x), y.replace('partenaire de son','partenaire de squash de son'))

    def test_pas_de_modification_dans_le_titre(self):
        x = 'Je veux trouver un partenaire de squash.'
        for y in ('Reprends « Mon partenaire de son choix ».', 'Écris “Mon partenaire de son choix”.', 'Voici "Partenaire de son choix".', 'Affiche `partenaire de son choix`.'):
            self.assertEqual(controle.resserrer(y,x),y)

    def test_sans_appui_reel(self):
        self.assertEqual(self.fusion(rendu(ajout(ancre='les clients attendent dehors')))['rejets'], ['piege:ancre'])
        self.assertEqual(self.fusion(rendu(f'<ajout>{PIEGE}</ajout>'))['rejets'], ['autre:ancre'])
        self.assertTrue(fusion.ancree('tout le monde ait tourné | que six tours', ATELIER))
        self.assertFalse(fusion.ancree('tout le monde ait tourné | avec un traiteur', ATELIER))
        self.assertFalse(fusion.ancree('planning', ATELIER), 'un seul mot ne prouve rien')

    def test_phrase_dictee_mal_balisee_jamais_perdue(self):
        phrase = 'Il faut que tout le monde ait tourné au moins une fois.'
        r = self.fusion(rendu(ajout(phrase, ancre='rien de tel')))
        self.assertIn(phrase, r['prompt'])
        self.assertEqual((r['angles'], r['rejets']), ([], []))

    def test_retrait_sans_trou(self):
        faux = ajout('Compte 99 places.')
        for brut, voulu in ((f'Un. {faux} Deux.', 'Un. Deux.'), (f'Un.\n\n{faux}\n\nDeux.', 'Un.\n\nDeux.'), (f'Un, {faux}, deux.', 'Un, deux.'),
                            (f'Un, {faux}.', 'Un.'), (f'Un :\n- a ;\n- {faux}\n- b.', 'Un :\n- a ;\n\n- b.'), (f'Un. {faux}', 'Un.'), (f'{faux} Deux.', 'Deux.')):
            self.assertEqual(fusion.lire(f'<demande>{brut}</demande>', ATELIER).demande, voulu, brut)

    def test_plusieurs_consignes_melangees(self):
        bonne = 'Mets en premier ceux qui tournent lentement.'
        r = self.fusion(rendu(ajout('Ajoute 40 chaises.') + ' ' + ajout() + ' ' + ajout(bonne, "tout le monde ait tourné", 'metier')))
        self.assertEqual(r['prompt'], f'{AVANT} {PIEGE} {bonne} {APRES}')
        self.assertEqual(([x['quoi'] for x in r['angles']], r['rejets']), (['piege', 'metier'], ['piege:nombre']))

    def test_balises_cassees_sans_fuite(self):
        for brut in (rendu().replace('</demande>', ''), rendu().replace('<demande>', 'Voilà.\n<demande>'), rendu().replace('</ajout>', ''),
                     f'{AVANT} {ajout()} {APRES}', '<think>hum</think>' + rendu()):
            p = self.fusion(brut)['prompt']
            self.assertEqual(p, f'{AVANT} {PIEGE} {APRES}', brut)

    def test_genre_inconnu_ne_fuit_pas_dans_le_journal(self):
        self.serveur.scenario = fixe(rendu(ajout('Compte 99 places.', quoi='zorglub')))
        self.plugin().rpc['ameliorer']({'texte': ATELIER, 'jeton': 'jeton-genre-1'})
        self.assertTrue(attendre(lambda: 'autre:nombre' in journal()))
        self.assertNotIn('zorglub', journal())

    def test_exemples_de_la_methode_passent_tous_les_controles(self):
        """Un exemple que le code rejetterait apprendrait au modèle à être rejeté."""
        exemples = re.findall(r'<exemple>\s*(?:<fil>([\s\S]*?)</fil>\s*)?<dictee>([\s\S]*?)</dictee>([\s\S]*?)</exemple>', (PAQUET / 'methode.txt').read_text('utf-8'))
        self.assertEqual(len(exemples), 6)
        total = 0
        for fil, dictee, sortie in exemples:
            r = fusion.lire(sortie, dictee + '\n' + fil, dictee)
            total += len(r.ajouts)
            if r.intacte:
                continue
            self.assertEqual((r.rejets, controle.disparus(dictee, r.demande), controle.revenus(dictee, r.demande), controle.limites_perdues(dictee, r.demande),
                              controle.nouveaux_nombres(r.demande, dictee + fil), controle.actes(r.demande, dictee)), ((), [], [], [], [], []), dictee[:40])
            self.assertEqual(A._defaut(r, dictee, ''), '')
            self.assertLessEqual(len(r.demande.split()), A.plafond(len(dictee.split())))
        self.assertGreaterEqual(total, 6)


# ─── 13. Défauts certains : une reprise, puis un refus clair ────────────────
LONGUE = ("Bon alors, je t'explique, ma première cliente elle m'a écrit hier soir, euh, elle est pas contente du tout parce que ma livraison est arrivée "
          "en retard et que deux cartons étaient mouillés. Bon, moi je veux la garder, hein, c'est la seule qui commande tous les mois. Du coup je lui propose de "
          "reprendre les cartons abîmés et de lui en rapporter des neufs jeudi, enfin non, vendredi, parce que jeudi j'ai le camion en révision. Je paie le retour, "
          "évidemment. Par contre je lui fais pas de remise, j'en ai déjà fait une en mars et je peux pas en refaire une tous les trois mois, tu vois. Écris-lui un "
          "message pour qu'elle soit rassurée et qu'elle me dise si vendredi lui va. Pas trop long, elle lit sur son téléphone entre deux clients.")
BONNE = ('Écris un message à ma première cliente pour qu’elle reste cliente : elle est la seule à commander tous les mois. Elle m’a écrit hier soir, mécontente, '
         'parce que ma livraison est arrivée en retard avec deux cartons mouillés. Je reprends les cartons abîmés à mes frais et j’en rapporte des neufs vendredi. '
         'Demande-lui si ce jour lui va. Pas de remise : j’en ai déjà fait une en mars et je ne peux pas en refaire une tous les trois mois. Assez court pour '
         'être lu sur un téléphone entre deux clients.')
INVERSEE = ('Écris un message à ta première cliente pour qu’elle reste. Elle t’a écrit hier soir : ta livraison est arrivée en retard, deux cartons étaient mouillés. '
            'Tu reprends les cartons à tes frais et tu en rapportes des neufs vendredi. Tu ne fais pas de remise, la dernière date de mars.')
REPONSE = 'Bonjour Madame, je suis désolé pour ce retard et ces deux cartons mouillés. Je vous en rapporte des neufs vendredi, à mes frais. Est-ce que ce jour vous convient ?'


class T16Defauts(Base):
    def test_bonne_reecriture_acceptee_du_premier_coup(self):
        self.serveur.scenario = fixe(f'<demande>{BONNE}</demande>')
        r = self.run_(LONGUE)
        self.assertEqual((r['prompt'], len(self.serveur.appels)), (BONNE, 1))
        self.assertEqual((r['a_verifier'], r['revenus'], r['ajoutes']), ([], [], []))

    def test_chaque_defaut_est_repris_une_fois_puis_refuse(self):
        recollee = LONGUE + ' Vérifie que le ton est bon.'
        for i, (mauvaise, code) in enumerate(((LONGUE, 'copie'), (recollee, 'copie'), ('INTACTE', 'copie'), (INVERSEE, 'voix'), (REPONSE, 'reponse'), ('Écris-lui.', 'perte'))):
            self.serveur.appels.clear()
            self.serveur.scenario = lambda a: a.repondre(f'<demande>{mauvaise if len(self.serveur.appels) == 1 else BONNE}</demande>')
            r = self.run_(LONGUE)
            self.assertEqual((r['prompt'], len(self.serveur.appels)), (BONNE, 2), code)
            self.assertIn('a été refusée', self.serveur.appels[1].message)
            self.assertNotIn('a été refusée', self.serveur.appels[0].message)
            self.assertEqual([e.erreur.code if e.erreur else 'ok' for e in r['_essais']], [code, 'ok'])
            self.serveur.appels.clear()
            self.serveur.scenario = fixe(f'<demande>{mauvaise}</demande>')
            r = self.plugin().rpc['ameliorer']({'texte': LONGUE, 'jeton': f'jeton-defaut-{i}'})
            self.assertEqual((r['ok'], r['code'], len(self.serveur.appels)), (False, code, 2))
            self.assertNotIn('prompt', r)

    def test_pas_de_faux_refus(self):
        self.assertFalse(controle.voix_inversee("C'est mon avis, dis-moi ce que tu en penses pour mon salon", 'Donne-moi ton avis sur mon salon.'))
        self.assertFalse(controle.voix_inversee('Je veux que tu me fasses une page pour ma boutique', 'Fais une page pour ma boutique.'))
        self.assertFalse(controle.voix_inversee('Je voudrais une page qui présente les horaires', 'Fais une page qui présente les horaires.'))
        self.assertFalse(controle.repond('Bonjour, tu peux écrire à Karim ?', 'Bonjour, écris à Karim.'))
        self.assertFalse(controle.repond('Écris à madame Lorin que je passe', 'Écris à madame Lorin pour lui dire que je passe.'))
        self.assertFalse(controle.recopie(LONGUE, BONNE))
        propre = 'Range les photos par année puis par lieu. ' * 25
        self.serveur.scenario = fixe(f'<demande>{propre}</demande>')
        self.assertTrue(self.run_(propre)['intact'], 'un long texte déjà net se garde sans échec')

    def test_intacte_au_caractere_pres(self):
        d = '  Remplace le titre par « Ouvert  dimanche »,\n\tne touche à rien @file:a.ts  \n'
        self.serveur.scenario = fixe('<demande>INTACTE</demande>')
        r = self.run_(d)
        self.assertEqual((r['prompt'], r['intact'], r['a_verifier'], len(self.serveur.appels)), (d, True, [], 1))

    def test_refaire_exige_autre_chose(self):
        self.serveur.scenario = lambda a: a.repondre(BONNE if len(self.serveur.appels) == 1 else 'Autre construction. ' + BONNE)
        r = self.run_(LONGUE, precedente=BONNE)
        self.assertTrue(r['prompt'].startswith('Autre construction.'))
        self.assertIn('angle mort plus profond', self.serveur.appels[0].message)


# ─── 14. Intégrité : nombres, corrections, refus, décisions, citations ──────
class T17Integrite(Base):
    def test_nombres_en_lettres(self):
        for dit, valeur in (('sept cent cinquante', 750), ('quatre-vingt-dix-sept', 97), ('soixante et onze', 71), ('vingt et un', 21), ('mille deux cents', 1200),
                            ('deux mille vingt-six', 2026), ('trente-huit', 38), ('dix-neuf', 19), ('quatre-vingts', 80), ('cent', 100), ('trois millions', 3000000)):
            self.assertEqual([v for v, _, _ in controle.nombres_dits('il faut ' + dit + ' euros')], [valeur], dit)
        self.assertEqual([v for v, _, _ in controle.nombres_dits('trois quatre personnes, cinq ou six')], [3, 4, 5, 6])
        self.assertEqual(controle.nouveaux_nombres('Rendez-vous à 22 h 30 pour 750 €', 'vingt-deux heures et demie, sept cent cinquante euros'), [])
        self.assertEqual(controle.nouveaux_nombres('1. Range.\n2. Trie.\n3. Jette.', 'range trie jette'), [])
        self.assertEqual(controle.nouveaux_nombres('Prévois douze jours et 45 minutes', 'prévois des jours'), ['12', '45'])

    def test_montant_en_lettres_perdu(self):
        self.assertEqual(controle.disparus('je mets trente euros, pas plus', 'Je participe un peu.'), ['trente euros'])
        self.assertEqual(controle.disparus('je mets trente euros, pas plus', 'Je mets 30 €, pas plus.'), [])
        self.assertEqual(controle.disparus('je mets 30 euros', 'Je mets trente euros.'), [])

    def test_correction_orale_ni_perdue_ni_ressuscitee(self):
        d = 'on sera trente-deux. Non, attends, vingt-huit. On part samedi, enfin non, dimanche, avec Victor, non, avec Lison'
        self.assertEqual(controle.disparus(d, 'On sera 28, départ dimanche avec Lison.'), [])
        self.assertEqual(controle.revenus(d, 'On sera 28, départ dimanche avec Lison.'), [])
        self.assertEqual(controle.revenus(d, 'On sera 28 (pas 32), départ dimanche et non samedi, avec Lison plutôt que Victor.'), ['trente-deux', 'samedi', 'Victor'])
        self.assertEqual(controle.revenus('450 euros, non négociable, et 3 devis', '450 euros et 3 devis'), [])
        for d in ('il affiche 60 euros au lieu de 30', 'on met 30 euros, enfin pour 25 personnes', '30 euros finalement pour 25 personnes'):
            self.assertEqual((controle.revenus(d, d), controle.disparus(d, 'rien')[0][:2]), ([], d.split(' euros')[0][-2:]), d)
        d = 'il m’en prend une trentaine et garde trente pour cent, non, trente-cinq'
        self.assertEqual((controle.disparus(d, 'Il en prend une trentaine et garde 35 %.'), controle.revenus(d, 'Il en prend une trentaine et garde 35 %.')), ([], []))
        d = 'passe le menu à treize euros, non, pas treize, douze cinquante, treize ça va gueuler'
        self.assertEqual((controle.disparus(d, 'Passe le menu à 12,50 €.'), controle.revenus(d, 'Menu à 12,50 €, pas 13.')), ([], []))
        self.assertEqual(controle.revenus('le foot c’est mardi, non, mercredi', 'Foot mercredi. Code mardi.', 'Je passe le code mardi.'), [])
        self.assertEqual(controle.revenus('jeudi, non, vendredi, jeudi le camion est pris', 'Vendredi : jeudi, le camion est pris.'), [])

    def test_compte_refait_plus_loin(self):
        d = 'On sera vingt-huit personnes. Ah si, y en a deux qui viennent, donc trente personnes.'
        self.assertEqual(controle.disparus(d, 'Nous serons 30 personnes.'), [])

    def test_refus_et_decision_perdus(self):
        self.assertEqual(controle.limites_perdues('fais le devis mais envoie rien à Karim', 'Fais le devis.'), ['fais le devis mais envoie rien à Karim'])
        self.assertEqual(controle.limites_perdues('fais le devis, n’envoie rien', 'Fais le devis sans rien envoyer.'), [])
        self.assertEqual(controle.limites_perdues('compare les deux, je trancherai', 'Compare les deux et choisis.'), [])
        self.assertEqual(controle.limites_perdues('compare les deux, je trancherai', 'Compare les deux.'), ['je trancherai'])
        self.assertEqual(controle.limites_perdues('faut que je tranche, dis-moi laquelle prendre', 'Dis-moi laquelle prendre.'), [])
        self.assertEqual(controle.limites_perdues('ils vont pas payer deux fois. Un bouton annuler, pas tout effacer, juste le dernier', 'Ajoute un bouton annuler.'), [])
        self.assertEqual(controle.limites_perdues('range tout, surtout ne supprime rien et touche pas au nom de domaine', 'Range tout.'), ['surtout ne supprime rien et touche pas au nom'])
        self.assertEqual(controle.actes('Envoie ce devis.', 'Ne lui envoie rien, rédige seulement le devis.'), ['envoie'])
        self.assertEqual(controle.actes('Publie la fiche.', 'Prépare la fiche sans la publier.'), ['publie'])
        self.assertEqual(controle.actes('Ne publie rien. Et envoie pas le mail.', 'planning'), [])
        self.assertEqual(controle.actes('Écris le mail et envoie-le.', "tu l'envoies à Karim"), [])

    def test_citations_liens_chemins_fichiers(self):
        d = 'garde « 2 places à 19 € », ouvre https://exemple.fr/a?b=1. Lis /srv/notes/plan et budget.xlsx, écris à lea@example.invalid'
        self.assertEqual(controle.disparus(d, d), [])
        self.assertEqual(controle.disparus(d, 'Garde le prix.'), ['2 places à 19 €', 'https://exemple.fr/a?b=1', '/srv/notes/plan', 'budget.xlsx', 'lea@example.invalid'])

    def test_invention_hors_balise_signalee_sans_bloquer(self):
        self.serveur.scenario = fixe(f'<demande>{AVANT} Limite chaque passage à 45 minutes, puis installe un minuteur. {APRES}</demande>')
        r = self.run_(ATELIER)
        self.assertEqual((r['ok'], r['ajoutes']), (True, ['45', 'installe']))

    def test_oubli_signale(self):
        self.serveur.scenario = fixe(rendu())
        self.assertEqual(self.run_(ATELIER + ' Il y a aussi un lot de 24 tabliers pour Lison.')['a_verifier'], ['24', 'Lison'])


# ─── 15. {{variables}} : au caractère près ──────────────────────────────────
class T18Variables(Base):
    D = 'Refais ce modèle : bonjour {{prenom}}, ta commande {{ commande.numero }} part le {{date|court}}. {{{signature}}} et encore {{prenom}}.'
    TOUTES = ('{{prenom}}', '{{ commande.numero }}', '{{date|court}}', '{{{signature}}}')

    def test_jamais_a_la_merci_du_modele(self):
        r = self.run_(self.D)
        for v in self.TOUTES:
            self.assertIn(v, r['prompt'])
        self.assertEqual(r['prompt'].count('{{prenom}}'), 2, 'une variable peut servir deux fois')
        self.assertNotIn('⟦', r['prompt'])
        dictee = self.serveur.appels[0].dictee
        self.assertNotIn('{{', dictee)
        self.assertIn('sans les remplir', self.serveur.appels[0].message)

    def test_oubliee_deformee_ou_recopiee_en_clair(self):
        for sortie in ('Refais ce modèle.', 'Refais ce modèle pour [variable1] et `⟦VARIABLE 2⟧`.', 'Refais ce modèle : {{prenom}}, {{ commande.numero }}.'):
            self.serveur.scenario = fixe(sortie)
            p = self.run_(self.D)['prompt']
            for v in self.TOUTES:
                self.assertEqual(p.count(v), 1, (v, p))

    def test_dans_un_bloc_et_avec_un_secret(self):
        bloc = '```\nBonjour {{nom}}\n```'
        d = bloc + "\nle mot de passe est Tr0ub4dor&Zx9 pour {{nom}}"
        p = self.run_(d)['prompt']
        self.assertIn(bloc, p)
        self.assertEqual(p.count('{{nom}}'), 2)
        self.assertNotIn('Tr0ub4dor', self.envoye())

    def test_accolades_ordinaires_intactes(self):
        self.assertEqual(texte.abriter('un objet {a: 1} et {{}} vides')[1], [])


# ─── 16. Preuve de ce qui a servi ───────────────────────────────────────────
class T19Preuve(Base):
    def test_journal_atteste_ou_vide(self):
        def s(a):
            a.entetes()
            a.brut('data: ' + json.dumps({'model': 'deepseek/deepseek-v4.1-flash', 'choices': [{'delta': {'content': 'Range zorglub.'}, 'finish_reason': 'stop'}]}) + '\n\n')
            a.brut('data: ' + json.dumps({'choices': [], 'usage': {'total_tokens': 900, 'completion_tokens_details': {'reasoning_tokens': 640},
                                                                 'commandcode': {'billing_source': 'go'}}}) + '\n\n')
            a.terminer()
        self.serveur.scenario = s
        rpc = self.plugin().rpc['ameliorer']
        r = rpc({'texte': 'range zorglub', 'jeton': 'jeton-preuve-1'})
        self.assertTrue(r['reflexion'])
        self.assertTrue(attendre(lambda: '"reflexion": 640' in journal()))
        ligne = json.loads(journal().splitlines()[-1])
        self.assertEqual({k: ligne['essais'][0][k] for k in ('servi', 'reflexion', 'jetons', 'source', 'code', 'effort')},
                         {'servi': 'deepseek/deepseek-v4.1-flash', 'reflexion': 640, 'jetons': 900, 'source': 'go', 'code': 'ok', 'effort': 'high'})
        self.assertGreaterEqual(ligne['ms'], 0)
        self.assertNotIn('zorglub', journal())
        self.serveur.scenario = parfait
        self.assertFalse(rpc({'texte': 'autre', 'jeton': 'jeton-preuve-2'})['reflexion'], 'une réflexion non attestée serait affirmée')

    def test_rpc_exposees(self):
        self.assertEqual(sorted(self.plugin().rpc), ['ameliorer', 'annuler', 'etat'])

    def test_emprunts_actifs_dans_la_consigne(self):
        """Chaque phrase déclarée dans SOURCES.md est réellement dans la consigne envoyée ; SOURCES=<dossier> la recherche aussi dans l'amont."""
        consigne = (PAQUET / 'methode.txt').read_text('utf-8')
        lignes = re.findall(r'^\| ([\w-]+) \| `([^`]+)` \| “(.+?)” \| (\d|Entrée|Fin|Ajout) \|', (PAQUET / 'SOURCES.md').read_text('utf-8'), re.M)
        self.assertEqual({l[0] for l in lignes}, {'prompt-master', 'hermes-enhance-prompt', 'master-prompt-mod', 'be-ambitious'})
        self.assertEqual(sorted(l[2] for l in lignes), sorted(re.findall(r'(?m)^(?:- )?"(.*?)"(?:$| Jamais)', consigne) + re.findall(r': "([^"]+)"\.$', consigne, re.M)))
        amont = os.environ.get('SOURCES')
        for depot, fichier, phrase, _ in lignes:
            self.assertIn(phrase, consigne)
            if amont:
                self.assertIn(phrase, (Path(amont) / depot / fichier).read_text('utf-8'), depot)


class T22Idees(Base):
    question = 'Comment progresser aux échecs ?'
    exemple = ('Tu es un entraîneur d’échecs spécialisé dans l’analyse de parties. '
               'Mon objectif est de progresser aux échecs. Pars de mes erreurs si tu les connais. '
               'Sinon, donne-moi un exercice qui distingue un oubli de menace d’un défaut de calcul. '
               'Montre-moi comment vérifier sur une position différente si j’ai corrigé cette erreur.')

    def test_expansion_effective(self):
        self.serveur.scenario = fixe('<demande>'+self.exemple+'</demande>')
        r = self.run_(self.question)
        self.assertTrue(r.get('expert'))
        self.assertEqual((r['prompt'], len(self.serveur.appels), r['optimiseur']), (self.exemple,1,'2.19.4'))
        corps = self.serveur.appels[0].corps
        s = corps['messages'][0]['content']
        self.assertEqual(r['methode'], A.optimizer.hashlib.sha256(s.encode()).hexdigest())
        for k in ('Tu es ', 'Detail mining:', 'Goal focusing:', 'What MUST and MUST NOT happen',
                  'Make the task deeper', 'never invent a fact', 'Do what the expert does'):
            self.assertIn(k,s)
        self.assertIn(self.question, self.envoye())
        for k in ('60 mots', 'INTACTE', 'plus courts que la dictée', 'investisseur', 'premier client'):
            self.assertNotIn(k,s+self.envoye())
        self.assertEqual(corps['reasoning_effort'], 'high')
        self.assertNotIn('tools',corps)

    def test_autres_sujets_et_autres_tournures(self):
        for sujet in ('Quel est le meilleur business online ?', 'C’est quoi le meilleur modèle économique ?',
                      'Comment créer ma première application ?', self.question, 'Je voudrais apprendre à dessiner.',
                      'Bon, en fait je veux me lancer dans la photo mais je ne sais pas du tout par où commencer.',
                      'Donne-moi des idées de vidéos originales', 'Comment je peux trouver plus de clients ?',
                      'Quelle stratégie pour apprendre le japonais ?', 'Aide-moi à choisir un vélo',
                      'Pourquoi mon pain ne lève pas ?', 'Je veux organiser un voyage en train.',
                      'Comment faire connaître mon jeu sans publicité payante ?', 'Quel projet lancer en ligne ?',
                      'J’aimerais construire une application pour organiser des sorties entre amis.'):
            with self.subTest(sujet=sujet): self.assertTrue(A.optimizer.profil(sujet))

    def test_besoins_fermes(self):
        for sujet in ('Quelle est la capitale du Japon ?', 'Combien font cinq fois dix ?', 'Comment ça va ?',
                      'Traduis en anglais : quel est le meilleur fromage ?', 'Écris à Paul que je veux apprendre à nager.',
                      'Corrige juste les fautes : quel est le meilleur business ?', 'Sans rôle, comment progresser au tennis ?',
                      'Tu es mon professeur. Comment apprendre le japonais ?', 'Comment progresser ? Réponds en une phrase.',
                      'Comment épeler le mot hippocampe ?', 'Agis comme un chef et propose un menu.',
                      'Quel est le meilleur temps du monde au cent mètres ?', 'Je veux choisir entre ⟦R1⟧ et B.',
                      'Comment choisir ? Ne dis rien de plus.', 'Quel est le meilleur plat ? Donne uniquement son nom.',
                      'Je veux savoir comment lancer ce projet. ' + 'garde toutes mes conditions. ' * 60):
            with self.subTest(sujet=sujet[:40]): self.assertFalse(A.optimizer.profil(sujet))

    def test_mode_precis_conserve(self):
        for t in ('/goal Comment progresser aux échecs ?', 'Comment progresser avec {{maVariable}} ?'):
            self.serveur.scenario = fixe('INTACTE')
            self.assertEqual(self.run_(t)['prompt'], t)
            self.assertEqual(self.serveur.appels[-1].corps['messages'][0]['content'],(PAQUET/'methode.txt').read_text('utf-8').strip())

    def test_aucun_texte_inutile_ou_permission(self):
        for rep in ('INTACTE', self.question+' Fais mieux.', 'Tu es le meilleur. Fais mieux.', self.exemple+' Publie mes parties.'):
            self.serveur.scenario = fixe(rep)
            with self.subTest(rep=rep[:9]),self.assertRaises(moteur.Echec): self.run_(self.question)

    def test_refaire_enrichi(self):
        self.serveur.scenario = fixe(self.exemple)
        r = self.run_(self.question,fil='Une partie amicale.',precedente='Version déjà vue.')
        corps = self.serveur.appels[0].corps
        self.assertIn('Make precise modifications', corps['messages'][0]['content'])
        self.assertIn('Version déjà vue.', self.envoye())
        self.assertIn('Une partie amicale.', self.envoye())
        self.assertTrue(r['expert'])

    def test_isoler_la_methode_du_sujet(self):
        base=(PAQUET/'methode.txt').read_text('utf-8').strip()
        for p in A.optimizer._ANGLES:
            with self.subTest(p=p):
                s=A.optimizer.consigne(base,p,False,False)
                self.assertNotIn('avance sous condition',s)
                self.assertNotIn('Les faits vérifiables doivent primer',s)
                if p!='activite': self.assertNotRegex(s, r'(?i)argent|premier client|entrepreneur|investisseur')
                if p!='apprentissage': self.assertNotIn('mémorisation',s)

    def test_refus_et_chiffre_essentiels(self):
        for demande, rep in [('Comment progresser aux échecs en 15 minutes par jour ?',self.exemple),
                            ('Comment progresser aux échecs sans publier mes parties ?',self.exemple),
                            (self.question, self.exemple+' Tu peux contacter mon entraîneur.')]:
            with self.subTest(demande=demande):
                self.serveur.scenario=fixe(rep)
                with self.assertRaises(moteur.Echec): self.run_(demande)

    def test_role_ne_ferme_pas_le_choix(self):
        q='Quelle est la meilleure activité en ligne pour moi ?'
        d=("Tu es spécialiste des activités en ligne à faible capital. Je veux comprendre les options. "
           "Décris la demande réelle et compare le temps requis pour chaque prestation. Montre comment vérifier le besoin avant de construire une offre.")
        self.serveur.scenario=fixe(d)
        sortie=self.run_(q)['prompt']
        self.assertNotIn('faible capital',sortie)
        self.assertIn('ce que tu sais',sortie)
        self.assertIn('Tranche',sortie)
        self.assertEqual(self.run_(q.replace('pour moi','à faible capital pour moi'))['prompt'].count('faible capital'),1)
        self.assertEqual(self.run_(q, fil='Mon budget est faible.')['prompt'].count('faible capital'),1)
        self.assertEqual(A.optimizer.ancrer(sortie,q,'','activite'),sortie)

    def test_choix_ouvert_pas_de_verdict_impose(self):
        d='Tu es spécialiste de la randonnée à petit budget. Je veux choisir des chaussures.'
        for q in ('Quelles sont les meilleures chaussures ?', 'Quel est le meilleur modèle ? Ne tranche pas.',
                  'Compare les meilleurs modèles.', 'Quel est le meilleur modèle ? Je ne veux pas de recommandation.',
                  'Quel est le meilleur modèle ? Présente les alternatives sans choisir.'):
            with self.subTest(q=q): self.assertNotIn('Tranche',A.optimizer.ancrer(d,q,'','choix'))
        self.assertEqual(A.optimizer.ancrer(d,'Comment créer une application ?','','creation'),d)

    def test_origine_gabarits(self):
        path = PAQUET/'prompt-optimizer'
        self.assertEqual(len([s for s in A.optimizer.lire(path) if s.endswith('.ts.txt')]),5)
        self.assertIn('GNU AFFERO GENERAL PUBLIC LICENSE', (path/'LICENSE.txt').read_text('utf-8'))
        if os.environ.get('OPTIMIZER_ORIGINAL'):
            for k in A.optimizer.lire(path):
                self.assertEqual((path/k).read_bytes(),(Path(os.environ['OPTIMIZER_ORIGINAL'])/json.loads((path/'sources.json').read_bytes())['files'][k]['path']).read_bytes())
        with tempfile.TemporaryDirectory(dir=BAC) as d:
            (Path(d)/'sources.json').write_bytes(b'{}')
            with self.assertRaises(ValueError): A.optimizer.lire(Path(d))


# ─── 17. Longues dictées : démêlées, enrichies, sans changer qui agit ───────
MULTI = ("Bon alors j'ai plusieurs trucs. Pour le potager partagé, je voudrais qu'on arrête de se marcher dessus, y a des parcelles que personne arrose et d'autres noyées, "
         "trouve une idée. Je paie l'adhésion à l'asso en janvier, moi, donc compte pas dessus avant. Ensuite pour la fête des récoltes faut une affiche, le texte seulement, "
         "Ilhan valide le texte et après j'enverrai le fichier à l'imprimeur, toi tu l'envoies pas. C'est le douze, non, le dix-neuf septembre, budget cent quarante euros. "
         "Et par ailleurs le tableur des graines il compte deux fois les sachets donnés, corrige juste la formule, touche pas aux lignes. Si Ilhan est pas là on garde l'affiche de l'an dernier.")
MULTI_BASE = ("Je veux un potager partagé où chaque parcelle reçoit ce qu'il lui faut, et une fête des récoltes annoncée à temps.\n\n"
              "Le potager\nCertaines parcelles ne sont arrosées par personne, d'autres sont noyées : trouve une idée pour qu'on arrête de se marcher dessus. {idee}"
              "Je paie l'adhésion à l'asso en janvier : ne compte pas dessus avant.\n\n"
              "La fête des récoltes\nÉcris le texte de l'affiche, le texte seulement, pour le dix-neuf septembre, avec un budget de cent quarante euros. {envoi} "
              "Si Ilhan n'est pas là, on garde l'affiche de l'an dernier.\n\n"
              "Le tableur des graines\nIl compte deux fois les sachets donnés. Corrige juste la formule, ne touche pas aux lignes.")
IDEE = ('<ajout quoi="metier" ancre="des parcelles que personne arrose">Raisonne en maraîcher : rends visible sur la parcelle elle-même le dernier arrosage, '
        'pour que le suivant décide sans consulter de planning.</ajout> ')
ENVOI = "Ilhan valide le texte, et après j'enverrai le fichier à l'imprimeur : ne l'envoie pas."
MULTI_BON = '<demande>' + MULTI_BASE.format(idee=IDEE, envoi=ENVOI) + '</demande>'
MULTI_PLAT = '<demande>' + MULTI_BASE.format(idee='', envoi=ENVOI) + '</demande>'
ORALE = ("bon en fait je veux faire un podcast sur les métiers anciens mais je sais pas du tout comment l'accrocher les gens écoutent trente secondes et ils partent j'ai déjà "
         "enregistré quatre épisodes avec mon oncle qui est tonnelier et c'est super intéressant mais au début on parle de la météo pendant deux minutes je vois bien que ça va pas "
         "je prends le micro de ma soeur donc pas besoin de matériel et je publierai moi-même quand Salomé aura écouté avant ça tu publies rien ce que je veux c'est que tu me trouves "
         "comment transformer ces épisodes pour qu'on ait envie de rester et peut-être un nom mais je choisirai le nom avec elle voilà et surtout on coupe pas les silences de mon oncle")
PRECISE = ("Dans le fichier des adhérents, remplace la colonne ville par la commune, trie par nom, supprime les lignes vides, garde les accents, et mets les numéros de téléphone au même format. "
           "Ne change pas les dates d'inscription. Ensuite, exporte le résultat en csv avec des points-virgules, vérifie que le nombre de lignes n'a pas bougé, et nomme le fichier adherents-propres.csv. "
           "Les adhérents sans adresse restent dans la liste, mais mets-les à la fin. Ne touche pas au second onglet, il sert à la trésorière pour ses comptes, et ne renomme pas le premier onglet "
           "non plus parce que le logiciel de la mairie le lit directement chaque lundi matin.")


class T23Acteurs(Base):
    def test_un_geste_garde_son_auteur(self):
        for dit, ecrit in (("Je veux aller au bon écran, je prends l'abonnement.", "Va au bon écran, prends l'abonnement."),
                           ("Je n'achète rien tant que je n'ai pas vu.", 'Achète le micro.'),
                           ('Lina valide la maquette puis je publie.', 'Je valide la maquette puis Lina publie.'),
                           ('Lina valide la maquette puis je publie.', 'Fais relire la maquette. Publie-la.'),
                           ("C'est elle qui choisit la salle.", 'Choisis la salle.'),
                           (MULTI, 'Une fois le texte validé par Ilhan, envoie le fichier à l’imprimeur.'), (ORALE, 'Transforme les épisodes. Publie-les ensuite.'),
                           ("Est-ce que je prends l'abonnement ou pas ?", "Prends l'abonnement."),
                           ("Je paierai le graphiste en mars.", 'Relis la maquette et paie le graphiste en mars.'),
                           ('Publie la page.', 'Je publierai la page.')):
            with self.subTest(dit=dit, ecrit=ecrit):
                self.assertTrue(gestes.deplaces(gestes.rendre(ecrit, dit), dit))

    def test_ce_qui_est_juste_passe(self):
        for dit, ecrit in (('Publie la page quand elle est prête.', 'Publie la page quand elle est prête.'), ('Il faut envoyer la facture à Paul.', 'Envoie la facture à Paul.'),
                           ('Je veux que tu envoies la facture à Paul.', 'Envoie la facture à Paul.'), ('Tu prends le fichier et tu envoies le résumé à Lina.', 'Prends le fichier et envoie le résumé à Lina.'),
                           ('Faut que je choisisse un nom, conseille-moi.', 'Choisis un nom et explique pourquoi.'), ('Je choisirai le nom moi-même.', 'Propose trois noms. Choisis des mots courts.'),
                           ("Est-ce que je prends l'abonnement ?", "Dis-moi si je dois prendre l'abonnement."), ('Je publierai la vidéo moi-même.', 'Ne publie pas la vidéo : je le ferai moi-même.'),
                           ('Je vais réserver la salle.', 'Je vais réserver la salle. Prends en compte sa taille.'), ("C'est elle qui choisit la salle.", 'Colette choisit la salle.'),
                           ("Installe rien, c'est Marc qui installe le logiciel.", "N'installe rien : Marc installe le logiciel."), ('Le bouton envoie deux fois la commande.', 'Corrige le bouton qui envoie deux fois la commande.'),
                           ("Sur la page j'arrive, je choisis la date, je paie la place.", 'Sur la page, la cliente choisit la date et paie la place. Le bouton dit « Paie ta place ».'),
                           ('Je choisis toujours le mauvais format.', 'Choisis le format qui convient.'), ('Je te laisse choisir le titre.', 'Choisis le titre.'),
                           ('Je valide la maquette avant.', 'Valide le parcours sur un téléphone.'), ('On publie vendredi.', 'Publie vendredi.'),
                           ('Publie rien avant que Lina ait validé.', 'Une fois que Lina a validé, publie la page.'),
                           (MULTI, 'Prépare le texte de l’affiche ; Ilhan le valide, puis j’envoie le fichier à l’imprimeur.')):
            with self.subTest(dit=dit, ecrit=ecrit):
                self.assertEqual((gestes.rendre(ecrit, dit), gestes.deplaces(ecrit, dit)), (ecrit, []))

    def test_retournement_evident_repare_sans_second_appel(self):
        for dit, ecrit, voulu in (("Alors moi je veux arriver au bon écran, je prends l'abonnement.", "Amène-moi au bon écran. Prends l'abonnement.", "Amène-moi au bon écran. Je prends l'abonnement."),
                                  ('Je paierai le graphiste en mars.', 'Tu paieras le graphiste au mois de mars.', 'Je paierai le graphiste au mois de mars.'),
                                  ("J'enverrai le devis moi-même à Karim.", 'Prépare le devis. Envoie le devis à Karim.', "Prépare le devis. J'enverrai le devis à Karim."),
                                  ("Je n'enverrai pas le mail.", "N'envoie pas le mail.", "Je n'enverrai pas le mail."),
                                  ("C'est ma comptable qui signe le contrat.", 'Signe le contrat.', 'Ma comptable signe le contrat.')):
            self.serveur.appels.clear()
            self.serveur.scenario = fixe(ecrit)
            self.assertEqual((self.run_(dit)['prompt'], len(self.serveur.appels)), (voulu, 1), dit)

    def test_hypothese_jamais_transformee_en_decision(self):
        for dit in ("Est-ce que je prends l'abonnement ?", "Si je prends l'abonnement, dis-moi ce que ça change.", "Je voudrais prendre l'abonnement, tu en penses quoi ?"):
            self.assertEqual(gestes.rendre("Prends l'abonnement.", dit), "Prends l'abonnement.", dit)

    def test_reprise_avec_le_passage_exact_puis_refus(self):
        d = "Je veux aller au bon écran, je prends l'abonnement."
        self.serveur.scenario = lambda a: a.repondre("Va au bon écran, prends l'abonnement." if len(self.serveur.appels) == 1 else "J'arrive au bon écran et je prends l'abonnement.")
        self.assertEqual(self.run_(d)['prompt'], "J'arrive au bon écran et je prends l'abonnement.")
        self.assertIn("« je prends l'abonnement »", self.serveur.appels[1].message.split('Passages déformés')[1])
        self.serveur.appels.clear()
        self.serveur.scenario = fixe("Va au bon écran, prends l'abonnement.")
        r = self.plugin().rpc['ameliorer']({'texte': d, 'jeton': 'jeton-acteur-1'})
        self.assertEqual((r['ok'], r['code'], len(self.serveur.appels)), (False, 'acteur', 2))
        self.assertIn('qui fait quoi', r['message'])

    def test_positions_exactes(self):
        for t in ("Ça œuvre — ﬁn. Je prends l’abonnement…", "İstanbul : je paie l’hôtel"):
            self.assertEqual(len(gestes.aplatir(t)), len(t))
            g, = gestes.relever(t)
            self.assertRegex(t[g.debut:g.fin], r'^(?:Je prends l’abonnement|je paie l’hôtel)')


class T24Chantiers(Base):
    def test_un_clic_une_mission_par_chantier(self):
        self.serveur.scenario = fixe(MULTI_BON)
        r = self.run_(MULTI)
        self.assertEqual((len(self.serveur.appels), r['expert'], r['optimiseur'], r['rejets'], len(r['angles'])), (1, True, '2.19.4', [], 1))
        self.assertEqual((r['a_verifier'], r['revenus'], r['ajoutes']), ([], [], []))
        self.assertEqual(r['prompt'].count('\n\n'), 3)
        for exact in ("Je paie l'adhésion", 'Ilhan valide le texte', "j'enverrai le fichier", 'cent quarante euros', 'Raisonne en maraîcher'):
            self.assertIn(exact, r['prompt'])
        self.assertNotIn('ajout', r['prompt'])

    def test_les_cinq_sources_dans_le_meme_appel(self):
        self.serveur.scenario = fixe(MULTI_BON)
        r = self.run_(MULTI, fil='Le potager compte douze parcelles.', precedente='Déjà vu.')
        s = self.serveur.appels[0].corps['messages'][0]['content']
        self.assertEqual(r['methode'], A.optimizer.hashlib.sha256(s.encode()).hexdigest())
        lignes = re.findall(r'^\| ([\w-]+) \| `[^`]+` \| “(.+?)” \|', (PAQUET / 'SOURCES.md').read_text('utf-8'), re.M)
        self.assertEqual({d for d, p in lignes if p in s}, {'prompt-master', 'hermes-enhance-prompt', 'master-prompt-mod', 'be-ambitious'})
        for p in re.findall(r'(?<!=)"([A-Z][^"\n]{12,})"', (PAQUET / 'chantiers.txt').read_text('utf-8')):
            self.assertIn(p, [x for _, x in lignes], 'phrase anglaise sans origine déclarée')
        for p in ('Detail mining:', 'Goal focusing:', 'Clarify milestones', 'Extract domain terms', 'Preserve the original', 'Make precise modifications'):
            self.assertIn(p, s)
        self.assertNotIn('[[', s)

    def test_voie_choisie(self):
        for d in (MULTI, ORALE, PRECISE):
            self.assertTrue(chantiers.concerne(d), d[:40])
        for d in ('salut', ATELIER, LONGUE, 'Range les photos par année puis par lieu. ' * 25, 'Traduis ce texte en anglais : ' + 'Le musée ouvre à dix heures. ' * 30,
                  'Franchement je suis fatigué, les journées passent et je cours partout. ' * 12, 'Quel est le meilleur business online ?'):
            self.assertFalse(chantiers.concerne(d), d[:40])
        self.assertFalse(chantiers.ouvert(PRECISE), 'une suite de tâches précises ne réclame pas d’idée')

    def test_releve_montre_avant_l_appel(self):
        self.serveur.scenario = fixe(MULTI_BON)
        self.run_(MULTI)
        releve = re.search(r'<releve>\n([\s\S]*?)\n</releve>', self.serveur.appels[0].message)[1]
        for p in ("Je paie l'adhésion à l'asso en janvier", "Ilhan valide le texte et après j'enverrai le fichier", 'Si Ilhan est pas là', 'touche pas aux lignes', 'douze est remplacé par dix-neuf'):
            self.assertIn(p, releve)
        for ligne in releve.splitlines():
            if ligne.startswith('- ') and 'remplacé' not in ligne:
                self.assertIn(ligne[2:], MULTI, 'le relevé doit citer, jamais reformuler')
        self.assertIn('je publierai moi-même quand Salomé aura écouté', chantiers.releve(ORALE))
        self.assertIn('je choisirai le nom avec elle', chantiers.releve(ORALE))

    def test_releve_absent_quand_rien_a_dire(self):
        self.run_('salut')
        self.assertNotIn('<releve>', self.envoye())

    def test_secret_absent_du_releve(self):
        d = MULTI + " Je paie avec le mot de passe Tr0ub4dor&Zx9 et j'enverrai le tout."
        self.serveur.scenario = fixe(MULTI_BON)
        self.assertIn('Tr0ub4dor&Zx9', self.run_(d)['prompt'])
        self.assertNotIn('Tr0ub4dor', self.envoye())
        self.assertEqual(self.envoye().split('<demande> :')[0].count('⟦SECRET1⟧'), 2, 'repère : une fois dans la légende, une fois dans la dictée')

    def test_simple_reformulation_reprise_une_fois(self):
        self.serveur.scenario = lambda a: a.repondre(MULTI_PLAT if len(self.serveur.appels) == 1 else MULTI_BON)
        r = self.run_(MULTI)
        self.assertEqual(([e.erreur.code if e.erreur else 'ok' for e in r['_essais']], len(r['angles'])), (['plat', 'ok'], 1))
        self.assertIn('praticien', self.serveur.appels[1].message)

    def test_texte_fidele_jamais_perdu_par_la_reprise(self):
        plat = fusion.lire(MULTI_PLAT, MULTI).demande
        for suite in (lambda a: a.repondre(MULTI_PLAT), lambda a: a.repondre('Écris-lui.'), lambda a: a.refuser(500)):
            self.serveur.appels.clear()
            self.serveur.scenario = lambda a: a.repondre(MULTI_PLAT) if len(self.serveur.appels) == 1 else suite(a)
            self.assertEqual((self.run_(MULTI)['prompt'], len(self.serveur.appels)), (plat, 2))

    def test_taches_precises_sans_reprise_ni_role(self):
        sortie = ('Dans le fichier des adhérents, remplace la colonne ville par la commune, trie par nom, supprime les lignes vides et garde les accents. Mets les numéros de téléphone au même format. '
                  'Les adhérents sans adresse restent, à la fin.\n\nNe change pas les dates d’inscription, ne touche pas au second onglet, qui sert à la trésorière, et ne renomme pas le premier : le logiciel de la mairie le lit chaque lundi matin.'
                  '\n\nExporte ensuite en csv avec des points-virgules, vérifie que le nombre de lignes n’a pas bougé et nomme le fichier adherents-propres.csv.')
        self.serveur.scenario = fixe(sortie)
        self.assertEqual((self.run_(PRECISE)['prompt'], len(self.serveur.appels)), (sortie, 1))

    def test_condition_oubliee_remise_avec_ses_mots(self):
        d = MULTI + ' Publie le programme seulement quand Ilhan aura relu.'
        self.serveur.scenario = fixe(MULTI_BON.replace('</demande>', ' Publie le programme.</demande>'))
        r = self.run_(d)
        self.assertTrue(r['prompt'].endswith('\n\nPublie le programme seulement quand Ilhan aura relu.'), r['prompt'][-200:])
        self.assertEqual(len(self.serveur.appels), 1)
        self.serveur.scenario = fixe(MULTI_BON.replace('</demande>', ' Une fois relu par Ilhan, publie le programme.</demande>'))
        self.assertTrue(self.run_(d)['prompt'].endswith('Une fois relu par Ilhan, publie le programme.'), 'condition reformulée : rien à remettre')

    def test_refus_perdu_remis(self):
        texte_ = 'Trouve une idée pour le potager.'
        self.assertTrue(chantiers.rappeler(texte_, "Trouve une idée. Et surtout ne supprime rien dans le tableau.").endswith('\n\nSurtout ne supprime rien dans le tableau.'))
        corrige = "Trouve une idée. Ne supprime rien, enfin non, plutôt supprime les vides."
        self.assertEqual(chantiers.rappeler(texte_, corrige), texte_, 'une phrase corrigée en route ne se recopie pas')

    def test_un_bloc_unique_est_aere(self):
        bloc = ' '.join(f'Pour {x}, garde le but en tête et montre ce qui change vraiment pour les gens qui viennent le dimanche avec leurs enfants. '
                        'Explique ensuite par quel geste commencer et ce qui prouvera que c’est réussi.' for x in ('le potager', 'la fête', 'le tableur'))
        self.assertEqual(chantiers.aerer(bloc).count('\n\n'), 2)
        self.assertEqual(chantiers.aerer(bloc).split(), bloc.split(), 'aucun mot ne bouge')
        self.assertEqual(chantiers.aerer('Pour le stand, fais simple. Pour la page, aussi.'), 'Pour le stand, fais simple. Pour la page, aussi.')

    def test_exemples_de_la_consigne_passent_les_controles(self):
        exemples = re.findall(r'<exemple>\s*<dictee>([\s\S]*?)</dictee>([\s\S]*?)</exemple>', (PAQUET / 'chantiers.txt').read_text('utf-8'))
        self.assertEqual(len(exemples), 3)
        for dictee, sortie in exemples:
            r = fusion.lire(sortie, dictee, dictee, chantiers.AJOUTS_MAX)
            self.assertEqual((r.rejets, controle.disparus(dictee, r.demande), controle.revenus(dictee, r.demande), controle.limites_perdues(dictee, r.demande),
                              controle.nouveaux_nombres(r.demande, dictee), controle.actes(r.demande, dictee), A._defaut(r, dictee, '', True)), ((), [], [], [], [], [], ''), dictee[:40])
            for f in (lambda t: gestes.rendre(t, dictee), lambda t: chantiers.rappeler(t, dictee), chantiers.aerer, lambda t: controle.resserrer(t, dictee)):
                self.assertEqual(f(r.demande), r.demande)
            self.assertLessEqual(len(r.demande.split()), chantiers.plafond(dictee))

    def test_interception_du_banc(self):
        """Le banc remplace `produire` : mêmes arguments, dans le même ordre, et `essais` transmis tel quel."""
        vus, essais, ancien = [], [], A.produire
        def faux(systeme, message, annule=None, moteurs=None, etape=None, essais=None, limite=None):
            vus.append((systeme, message, essais))
            return types.SimpleNamespace(texte=MULTI_BON, erreur=None, reflexion=0, moteur=M('commandcode', 'banc', 'Banc'))
        A.produire = faux
        try:
            r = A.ameliorer(MULTI, fil='', essais=essais)
        finally:
            A.produire = ancien
        self.assertEqual((r['modele'], r['fil'], len(vus), self.serveur.appels), ('banc', False, 1, []))
        self.assertIs(vus[0][2], essais)

    def test_oral_enorme_sans_ponctuation_reste_rapide(self):
        for d in (('je veux que tu fasses la page et je prends le train si Lina valide pas le devis avant de payer ' * 700)[:60000], "n'" * 30000, "c'est ma " * 6600, 'je ne me le ' * 5000):
            t = time.monotonic()
            chantiers.concerne(d), chantiers.releve(d), gestes.deplaces(d, d), chantiers.rappeler('Publie.', d)
            self.assertLess(time.monotonic() - t, 5)


class T13Utilite(unittest.TestCase):
    def test_decimale_et_version(self):
        d = 'Tu es spécialiste des logiciels. Je veux savoir si Outil 3.14 est le meilleur logiciel. Choisis selon son usage.'
        a = A.optimizer.ancrer(d, 'Quel est le meilleur logiciel pour moi ?', '', 'choix')
        self.assertIn('Outil 3.14 est le meilleur',a)
        self.assertIn('Tranche',a)
        self.assertEqual(A.optimizer.ancrer(d, 'Est-ce le meilleur ? Donne le top 3 et les benchmarks.', '', 'choix'),d)
        self.assertEqual(A.portee.alteration('Utilise 3.14','Utilise 3. Prends ceci. 14'),'perte')
        self.assertEqual(A.portee.alteration('Il faut lire 2,75 %','Le taux est de 2,75 %.'),'')
    def test_rien_retire(self):
        d = 'Traite chaque problème dans tous mes projets.'
        self.assertEqual(A.portee.alteration(d,"Si un tiers doit agir, ce n'est pas un problème."),'perte')
        self.assertEqual(A.portee.alteration(d,'Distingue un problème technique et une attente. Traite les deux.'),'')
        self.assertEqual(A.portee.alteration('Exclus les retards de chaque projet.','Écarte les dossiers en retard.'),'')
    def test_un_ajout_pas_une_liste(self):
        base=(PAQUET/'methode.txt').read_text('utf-8').strip()
        for spec in (base,A.optimizer.consigne(base,'apprentissage',False,False), A.chantiers.consigne((PAQUET/'chantiers.txt').read_text('utf-8'),False,False)):
            self.assertIn('immédiatement la partie faisable',spec)
            self.assertIn('elle n’en retranche pas',spec)


class T13Mandat(Base):
    def test_dispense_inventee(self):
        source="Inspecte chaque pièce du vélo et dis-moi quoi faire."
        for ajout in ("Commande sans attendre mon accord.","Fais au mieux, sans me consulter.","Tu as carte blanche.","Je t'autorise à accepter l'offre.","Pas besoin de mon accord.","Avance sans ma validation."):
            with self.subTest(ajout=ajout): self.assertEqual(A.portee.alteration(source,ajout),'engagement')
    def test_autorisation_ou_interdiction_reelle(self):
        for s in ("Tu as carte blanche.","Tu peux réparer le vélo sans attendre mon accord.","Ne commande rien sans mon accord."):
            self.assertEqual(A.portee.alteration(s,s),'')
        self.assertEqual(A.portee.alteration('Aide-moi à choisir.','Ne commande rien sans mon accord.'),'')
    def test_pas_de_filtre_dissimule(self):
        self.assertEqual(A.portee.alteration('Vérifie tous les stocks.','Ne retiens comme écarts que ceux de la semaine.'),'perte')
    def test_rejet_au_clic(self):
        self.serveur.scenario = fixe('Occupe-toi du stand sans attendre mon accord.')
        with self.assertRaises(moteur.Echec) as ctx:self.run_('Mets en place le stand.')
        self.assertEqual(ctx.exception.code,'engagement')
        self.assertEqual(len(self.serveur.appels),2)


class T13Recadrage(unittest.TestCase):
    def test_marque_et_nom_ordinaires(self):
        for nom in ('SonDuBois','AirTable','eBookStudio'):
            self.assertTrue(A.portee.fragile('Pour '+nom+', explique les formats.','Explique ces formats.'))
            self.assertFalse(A.portee.fragile('Pour '+nom+', explique les formats.','Explique les formats de '+nom+'.'))
        self.assertFalse(A.portee.fragile('Comment réserver un billet ?','Montre-moi la réservation.'))
    def test_un_droit_n_est_pas_un_refus(self):
        for t in ("Fais-le sans me demander de choisir.", "Pas une vue générale : donne un exemple.","Limite-toi au premier atelier."):
            self.assertTrue(A.portee.fragile('Explique comment organiser les ateliers.',t))
            self.assertFalse(A.portee.fragile(t,t))
    def test_piece_attribuee(self):
        self.assertTrue(A.portee.fragile('Tu as créé des dessins trop petits.','Mes dessins sont trop petits.'))
        self.assertTrue(A.portee.fragile("Tu fais vraiment des dessins de travers.","Mes dessins sont de travers."))
        self.assertFalse(A.portee.fragile('Tu as créé des dessins trop petits.','Agrandis les dessins que tu as faits.'))
        self.assertFalse(A.portee.fragile('Tu as créé mes dessins hier.','Conserve mes dessins.'))


class T131Perimetre(Base):
    def test_ressource_pas_execution(self):
        a='Trouve des moyens pour refaire la terrasse.'
        self.assertIn('départager',A.portee.intention(a))
        self.assertTrue(A.portee.substitution(a,'Refais la terrasse avec ce que tu trouves.'))
        self.assertFalse(A.portee.substitution(a,'Compare les moyens pour refaire la terrasse en fonction des supports.'))
        self.assertFalse(A.portee.substitution(a,'Compare disponibilité et commandes des fournisseurs.'))
    def test_meme_quand_un_reproche_est_decrit(self):
        a='Cherche un outil pour ajuster les couleurs, car là, tu fais du mauvais travail.'
        self.assertTrue(A.portee.substitution(a,'Refais la mise en couleur.'))
        self.assertFalse(A.portee.substitution(a,'Cherche la solution de réglage adaptée et explique la différence.'))
    def test_aussi_executer_si_demande(self):
        for source in ('Trouve les outils puis installe-les.', 'Je veux que tu trouves les logiciels et que tu les installes.', 'Trouve des solutions et utilise la plus sûre.', 'Identifie un prestataire et commande le transport.'):
            self.assertFalse(A.portee.intention(source))
            self.assertFalse(A.portee.substitution(source,source))
    def test_processus_complet(self):
        d='Comment prépares-tu les tournées ? Explique les étapes.'
        self.assertTrue(A.portee.substitution(d,'Détaille seulement la première tournée.'))
        self.assertTrue(A.portee.substitution(d,'Montre-le sur cette tournée plutôt qu’en général.'))
        self.assertFalse(A.portee.substitution(d,'Décris les étapes de bout en bout, avec un exemple de tournée.'))
        self.assertFalse(A.portee.substitution('Explique les étapes seulement pour la première tournée.','Détaille seulement la première tournée.'))
    def test_fait_indisponible(self):
        d='Quand aura lieu cette fête ?'
        self.assertTrue(A.portee.substitution(d,'Indique la date exacte même si elle est inconnue.'))
        self.assertFalse(A.portee.substitution(d,'Indique la date exacte si elle est publique.'))
        self.assertFalse(A.portee.substitution(d,'Indique le jour s’il est connu, et sinon ce qui manque.'))
        self.assertFalse(A.portee.substitution(d,'Ne donne la date exacte si elle est inconnue sous aucun prétexte.'))
    def test_ne_pas_accepter_une_derive_comme_secours(self):
        from unittest.mock import patch
        with patch.object(A, '_defaut', return_value='plat'):
            self.serveur.scenario=fixe('Refais la charpente avec les outils de ton choix.')
            with self.assertRaises(moteur.Echec) as ctx:self.run_('Compare les outils pour refaire la charpente.')
        self.assertEqual(ctx.exception.code,'perte')
    def test_guide_recu_sans_reponse_ajoutee(self):
        self.assertIn('<intention>',A.message('Trouve des ressources pour apprendre la reliure.'))
        self.assertNotIn('<intention>',A.message('Traduis le passage en allemand.'))
        self.assertIn('toute son étendue',A.optimizer._EFFET)
        self.assertIn('toute son étendue',(PAQUET/'chantiers.txt').read_text('utf-8'))
        self.assertIn('toute son étendue',(PAQUET/'methode.txt').read_text('utf-8'))


class T1311Fidelite(unittest.TestCase):
    def test_decision_negative_inventee(self):
        for a,b in [('Trouve des moyens pour refaire le sol.', 'Ne les installe pas.'),('Explique-moi les étapes du projet.', 'Ne lance pas les travaux.'),('Trouve des solutions pour calculer le prix.', 'Ne modifie rien.')]:
            self.assertTrue(A.portee.substitution(a,b))
            self.assertFalse(A.portee.substitution(a+' '+b,b))
            self.assertFalse(A.portee.substitution(a,'Distingue les solutions avec et sans installation.'))
    def test_condition_quand_le_contexte_est_inconnu(self):
        t='Tu es mon conseil.\nTu ne connais ni mes horaires, ni mes outils : ne les invente pas, indique ce qui changerait le choix.'
        p=A.optimizer.ancrer(t,'Quel est le meilleur logiciel ?','','choix')
        self.assertIn('Si ces éléments ne sont pas établis',p)
        self.assertIn('mes horaires, mes outils',p)
        self.assertEqual(p.count('changerait'),1)
        self.assertIn('Tu ne connais ni',A.optimizer.ancrer(t,'Tu ne connais ni mes horaires ni mes outils. Quel est le meilleur logiciel ?','','choix'))
    def test_suspension_du_choix(self):
        d='Compare les services de transport.'
        for ajout in ('Ne décide pas encore.', 'Ne choisis rien pour le moment.', 'Ne tranche pas maintenant.'):
            self.assertTrue(A.portee.substitution(d,ajout))
            self.assertFalse(A.portee.substitution(d+' Je trancherai.',ajout))
            self.assertFalse(A.portee.substitution(d+' '+ajout,ajout))
        self.assertFalse(A.portee.substitution(d,'Explique comment choisir sans attendre une livraison en retard.'))
    def test_vrai_refus(self):
        self.assertFalse(A.portee.substitution('Cherche un prestataire sans commander.', 'Ne commande rien.'))
        self.assertFalse(A.portee.substitution('Explique les étapes de ce chantier, ne lance rien.', 'Ne lance pas les travaux.'))


class T14Intitule(unittest.TestCase):
    autre = "Autre chose : améliore le calendrier du club, on n’y voit pas les réservations de la salle. Je veux aussi une idée pour accueillir les visiteurs et un moyen simple de savoir si chacun a compris où aller."
    texte = "Le bulletin de 18 h ne correspond pas à ce qu’on s’était dit. Je voulais un bulletin en mode Phare.\n\n"+autre
    sorti = "Je veux revoir le bulletin de 18 h et le calendrier.\n\nLe bulletin de 18 h\nMontre-moi ce qui change.\n\nCalendrier\nClarifie les réservations de la salle."

    def test_retour_dans_le_bon_sujet(self):
        x=A.chantiers.rappeler(self.sorti,self.texte)
        self.assertIn('Le bulletin de 18 h en mode Phare\n', x)
        self.assertEqual(x.replace(' en mode Phare',''),self.sorti)
        self.assertEqual(A.chantiers.rappeler(x,self.texte), x)

    def test_ne_pas_imposer_un_mode(self):
        for a in ('Je ne voulais pas de bulletin en mode Phare.', 'Je voulais un bulletin en mode Phare, enfin non, en mode Nuit.',
                  'Je voulais un bulletin en mode Phare ou en mode Nuit.', 'Je voulais un bulletin en mode Phare si le club le valide.',
                  'Je voulais un bulletin en mode Phare. Oublie le mode Phare.', 'Je voulais un bulletin en mode Phare. Finalement on garde la version actuelle.',
                  'Il disait : « Je voulais un bulletin en mode Phare. »', 'Je voulais un bulletin en mode Phare Blanc.'):
            with self.subTest(a=a):
                d=self.texte.replace('Je voulais un bulletin en mode Phare.', a)
                self.assertEqual(A.chantiers.rappeler(self.sorti, d),self.sorti)

    def test_ambiguite_pas_de_collage(self):
        for d in (self.sorti.replace('Le bulletin de 18 h','Le bilan de 18 h'), self.sorti.replace('Le bulletin de 18 h','Le bulletin de 20 h'),
                  self.sorti + '\n\nLe bulletin de 18 h\nDeuxième cas.', self.sorti.replace('Le bulletin de 18 h','Le bulletin de 18 h en mode Nuit')):
            with self.subTest(d=d):self.assertEqual(A.chantiers.rappeler(d, self.texte), d)

    def test_pas_de_retour_sur_un_choix_plus_recent(self):
        for fin in ('Finalement je préfère une autre version.', 'Oublie ce que je viens de dire.', 'Non, plutôt en mode Nuit.', 'En fait on change de mode.'):
            with self.subTest(fin=fin):
                d=self.texte+'\n\n'+fin
                self.assertEqual(A.chantiers.rappeler(self.sorti,d),self.sorti)

    def test_refus_si_la_restitution_serait_ambigue(self):
        d=self.sorti.replace('Le bulletin de 18 h','Le bulletin initial')
        self.assertEqual(A._defaut(A.fusion.Rendu(d), self.texte, '', True), 'perte')


class T14Reference(unittest.TestCase):
    def test_retour_a_la_source(self):
        for d in ("Le document ne correspond pas à ce qu’on s’était dit.",
                  "Le relevé reçu est loin de ce que je voulais dans notre échange.",
                  "Dans cette conversation, je t’avais dit autre chose. Je m’attendais à mieux.",
                  "Le support livré, c’est pas du tout comme on avait convenu."):
            with self.subTest(d=d):
                g=A.chantiers.releve(d)
                self.assertIn('source de l’écart',g); self.assertIn('même cas',g)
                self.assertNotIn('source de l’écart',A.chantiers.releve(d, False))

    def test_pas_de_recherche_indue(self):
        for d in ("Je déteste ce document.", "L’appli ne me convient pas. Autre chose : notre conversation concerne les animaux.",
                  "Je suis très satisfait de ce qu’on s’était dit.",
                  "Oublie notre conversation. Ce n’est pas ce que je voulais.",
                  "Ne retourne pas dans notre conversation, le document ne correspond pas.",
                  "Traduis : le document ne correspond pas à ce qu’on s’était dit.",
                  "Le design n’est pas ce qu’on s’était dit mais ce n’est plus la priorité.",
                  "Message à écrire : je m’attendais à mieux dans notre échange.",
                  "Je m’attendais à mieux.\n\nTu te souviens de notre conversation ?"):
            with self.subTest(d=d):self.assertNotIn('source de l’écart', A.chantiers.releve(d))

class T14Couverture(Base):
    incident = ("Le direct de 17 h avec Clovis ne ressemble pas à ce que j’avais imaginé. Dans nos échanges, je voulais entendre les questions de la salle et pas seulement le micro du présentateur.")
    projet = ("Autre chose : je veux que tu améliores la fiche de la bibliothèque. Prépare une vraie version pour les visiteurs, indique les heures d’ouverture et explique comment accéder aux archives quand il n’y a personne au guichet. Puis trouve une solution pour un lecteur qui ne connaît pas le classement.")
    dictee = incident + '\n\n' + projet
    partiel = "Améliore la fiche de la bibliothèque : je veux qu’un visiteur trouve les horaires, l’accès aux archives quand le guichet est vide et la marche à suivre sans connaître le classement. Mets-toi à sa place à l’entrée : quel premier panneau lui manque pour trouver son chemin ?"
    complet = "Le direct avec Clovis à 17 h ne correspond pas à ce que je voulais : entendre les questions du public, pas le seul présentateur. La différence s’entendrait au moment où une personne sans micro intervient.\n\n" + partiel

    def test_sujet_entier_perdu(self):
        self.assertTrue(A.chantiers.concerne(self.dictee))
        self.assertEqual(A._defaut(A.fusion.Rendu(self.partiel), self.dictee, '', True), 'perte')

    def test_echec_des_deux_essais(self):
        self.serveur.scenario = fixe('<demande>'+self.partiel+'</demande>')
        with self.assertRaises(moteur.Echec) as exc: self.run_(self.dictee)
        self.assertEqual(exc.exception.code, 'perte')
        self.assertEqual(len(self.serveur.appels), 2)

    def test_reprise_ciblee(self):
        def jeu(a):
            v = self.partiel if len(self.serveur.appels)==1 else self.complet
            a.repondre('<demande>'+v+'</demande>')
        self.serveur.scenario = jeu
        r = self.run_(self.dictee)
        self.assertEqual(len(self.serveur.appels), 2)
        self.assertIn('Clovis', r['prompt']); self.assertIn('17 h', r['prompt'])
        self.assertIn('Repères de sujets', self.serveur.appels[0].message)
        self.assertIn('Clovis', self.serveur.appels[1].message.split('Passages déformés')[-1])

    def test_un_indice_isole_ne_vaut_pas_perte_du_sujet(self):
        for sortie in (self.complet, self.complet.replace('17 h', 'dix-sept heures'),
                       self.complet.replace('Clovis', 'la personne invitée'), self.complet.replace('17 h','l’heure habituelle')):
            self.assertFalse(A.chantiers.groupes_absents(self.dictee, sortie))

    def test_pas_de_deux_faux_indices(self):
        for debut in ('Je verrai Clarisse en public pour le débat.', 'Le direct de 17 h ne marche pas.',
                      'Cette journée dure de 17 h à 18 h.', 'Je travaille sur ⟦SECRET1⟧ avec Clovis à 17 h.',
                      'Clovis et Simone doivent rester des exemples et pas des obligations.',
                      'Je ferai un passage avec Clovis à 17 h, enfin non, à 19 h.'):
            with self.subTest(d=debut):
                self.assertFalse(A.chantiers.groupes_absents(debut+'\n\n'+self.projet, self.partiel+' Rendez-vous à 19 h.'))

    def test_sujets_non_adjacents(self):
        entree=self.projet+'\n\n'+self.incident+'\n\nLe rendez-vous avec Elsa à 11 h est maintenu.'
        perdu=A.chantiers.groupes_absents(entree,self.partiel+' Rendez-vous avec Elsa à 11 h.')
        self.assertEqual(len(perdu),1);self.assertIn('Clovis',perdu[0]);self.assertNotIn('Elsa',perdu[0])


class T14Contrat(Base):
    annexe="La couverture reste à revoir. Soit on change de papier, soit on garde le premier."
    cap="La priorité, c’est que tu termines le chapitre. Dis-moi pourquoi tu t’es arrêté."
    principal="Termine le chapitre en priorité. Dis-moi où tu t’es arrêté, pourquoi et quel passage tu peux déjà finir."
    def test_isoler_ce_qui_ne_commande_pas(self):
        brut=self.annexe+" Ce n’est pas la priorité : "+self.cap
        c=A.cadrage.analyser(brut)
        self.assertEqual(c.mode,'priorite');self.assertIn('chapitre',c.actif);self.assertNotIn('papier',c.actif)
        self.assertIn(self.annexe,c.joindre(self.principal))
        self.assertTrue(c.verifier(self.principal+' Compare les papiers.'))
        self.assertTrue(c.verifier('Compare les papiers, puis termine le chapitre.'))
        self.assertFalse(c.verifier(self.principal))
    def test_geste_en_cours_pas_suspendu(self):
        d='Tu les télécharges un à un. Pas comme ça ! Il existe une commande pour les télécharger en bloc.'
        c=A.cadrage.analyser(d);self.assertEqual(c.mode,'procede')
        for b in ("Il existe une commande en bloc ? Ne lance rien.","Je veux seulement savoir si on peut les télécharger en bloc.","Vérifie si on peut les télécharger en bloc sans rien faire pour le moment.","Il existe une commande en bloc ? Attends ma confirmation.","Lance tout en bloc maintenant."):
            self.assertTrue(c.verifier(b),b)
        self.assertFalse(c.verifier('Je veux les télécharger en bloc plutôt qu’un à un. Vérifie si la commande existe et ce qu’elle inclut.'))
    def test_ordre_dit(self):
        for s in ('Ne fais rien : je veux seulement savoir si une commande existe pour tout faire en bloc.', 'Je les transfère un par un et je veux garder cette méthode.', 'Arrête tout. Pas un par un ! Trouve la commande pour tout transférer directement.', 'Ne déplace rien, même en bloc. Explique-moi comment faire un par un.', 'Exécute le transfert en lot maintenant plutôt qu’un par un.', 'Ce n’est pas une priorité mais fais aussi la maquette. La priorité est de finir le chapitre.', 'Change la couverture. Ce n’est pas la priorité : la priorité est la dernière page.', 'Traduis : « Ce n’est pas la priorité : la priorité est de corriger les annonces. »'):
            self.assertEqual(A.cadrage.analyser(s).mode,'',s)
    def test_une_action_passee_est_un_constat(self):
        fin=' Ce n’est pas la priorité : la priorité est de finir la brochure.'
        self.assertEqual(A.cadrage.analyser("Ce que j'ai installé est lent."+fin).mode,'priorite')
        for obligation in ("Installe le logiciel.", "Je le publierai quand je serai prêt.", "Lina valide les épreuves."):
            self.assertFalse(A.cadrage.analyser(obligation+fin).mode)
    def test_pas_de_contamination(self):
        for sujet in ['La toiture est rouge.','Il reste un souci avec la vitrine.','Le serveur fonctionne mal.']:
            d=sujet+" Ce n'est pas la priorité. La priorité est de corriger les stocks."
            c=A.cadrage.analyser(d);self.assertEqual(c.mode,'priorite');self.assertNotIn(sujet,c.actif)
            self.assertFalse(c.verifier('Corrige les stocks. Vérifie le total sur une référence connue.'))
    def test_integration(self):
        d=self.annexe+" Ce n’est pas la priorité : "+self.cap
        self.serveur.scenario=fixe('<demande>'+self.principal+'</demande>')
        r=self.run_(d,fil='Compare les papiers.',precedente='Lance une comparaison des papiers.')
        self.assertNotIn('papier',self.envoye());self.assertNotIn('couverture',self.envoye());self.assertIn('chapitre',self.envoye())
        self.assertEqual(len(self.serveur.appels),1);self.assertEqual(r['prompt'].count(self.annexe),1);self.assertTrue(r['prompt'].startswith(self.principal));self.assertFalse(r['fil'])
    def test_refaire_precedente_isolee(self):
        d = self.annexe + ' Ce n’est pas la priorité : ' + self.cap
        ancienne = A.cadrage.analyser(d).joindre(self.principal)
        self.serveur.scenario = fixe('<demande>'+self.principal+'</demande>')
        with self.assertRaises(moteur.Echec) as exc:
            self.run_(d, precedente=ancienne, fil='Autre papier à recommander.')
        self.assertEqual(exc.exception.code, 'copie')
        self.assertEqual(len(self.serveur.appels), 2)
        self.assertNotIn('papier', self.envoye())
        self.assertIn('Nouvel essai', self.envoye())

    def test_refaire_intacte_pas_de_fausse_variante(self):
        d = self.annexe + ' Ce n’est pas la priorité : ' + self.cap
        self.serveur.scenario = fixe('<demande>INTACTE</demande>')
        with self.assertRaises(moteur.Echec) as exc:
            self.run_(d, precedente=self.principal)
        self.assertEqual(exc.exception.code, 'copie')

    def test_livrable_avant_motif_ou_qualificatif(self):
        for d in ('Je veux un support pour comprendre. Refais les affiches du musée.',
                  'Je voudrais que tu me refasses ces slides pour mieux comprendre le mécanisme.',
                  'Crée un schéma pour apprendre le cycle de l’eau.',
                  'Il faut que tu trouves de meilleurs exemples pour mon cours.',
                  'Améliore ces prompts pour avoir un meilleur rendu.'):
            with self.subTest(d=d): self.assertEqual(A.optimizer.profil(d), 'production')

    def test_pas_de_production_inventee(self):
        for d in ('Apprends-moi à créer une affiche.', 'Comment je refais une affiche ?',
                  'La personne crée un visuel pour comprendre.', 'Je dois choisir la meilleure présentation.',
                  'Ne refais pas cette présentation.', 'Traduis : crée un schéma.',
                  'Explique-moi comment tu refais les textes.', 'Comment on crée un visuel ?',
                  'Il me dit « refais ces pages », pourquoi ?', 'Je choisis le titre et tu gardes le reste.'):
            with self.subTest(d=d): self.assertNotEqual(A.optimizer.profil(d), 'production')

    def test_refus_conserve_original(self):
        d='Tu classes mes dossiers un par un. Pas comme ça. Il existe une commande pour classer les dossiers en bloc.'
        self.serveur.scenario=fixe('Je veux seulement savoir si on peut classer les dossiers en bloc. Ne touche à rien.')
        with self.assertRaises(moteur.Echec)as exc:self.run_(d)
        self.assertEqual(exc.exception.code,'perte');self.assertEqual(len(self.serveur.appels),2)
    def test_aucun_modele_sur_un_secret_ou_une_commande_speciale(self):
        for debut in ('/x ', '⟦SECRET1⟧ ', 'Traduis exactement ceci : '):
            c=A.cadrage.analyser(debut+self.annexe+' Ce n’est pas la priorité : '+self.cap)
            self.assertFalse(c.mode)
    def test_pas_de_modification_de_la_branche_normale(self):
        for d in ['Quel est le meilleur logiciel ?','Rédige un bref message au bureau.','Je garde la main sur le paiement.','Ajuste les marges puis contrôle le document.','Le choix est secondaire mais tu dois faire les deux.']:
            c=A.cadrage.analyser(d);self.assertFalse(c.mode);self.assertEqual(c.actif,d);self.assertEqual(c.joindre(d),d)
    def test_marquage_des_sources(self):
        self.serveur.scenario=fixe('<demande>'+self.principal+'</demande>')
        self.run_(self.annexe+' Ce n’est pas la priorité : '+self.cap)
        s=self.serveur.appels[0].corps['messages'][0]['content']
        for p in ('What MUST','Carry over decisions','never invent a fact','Make the task deeper','Do what the expert does','Maintain core intent:'):self.assertIn(p,s)


class T141Resultat(Base):
    def test_quete_implicite(self):
        x='Tu as trouvé quoi pour les ateliers ? Tu peux me donner les liens des ateliers et leur site ?'
        self.assertEqual(A.portee.aiguillage(x),'recherche')
        for y in ('Si les ateliers ne sont pas connus, demande-moi lesquels avant de chercher.',
                  'Demande-moi les noms des ateliers avant de commencer.',
                  'Donne les liens. Demande-moi la liste des ateliers si elle est absente.'):
            with self.subTest(y=y): self.assertEqual(A.portee.alteration(x,y),'perte')
        for y in ('Demande-moi la région si nécessaire et cherche les ateliers.',
                  'Si les liens sont absents, donne la requête utile pour identifier les ateliers.',
                  'Ne me demande pas les noms des ateliers, cherche-les.',
                  'Si tu hésites entre deux départements, demande-moi lequel.'):
            with self.subTest(y=y): self.assertEqual(A.portee.alteration(x,y),'')
    def test_recherche_pas_un_simple_bilan(self):
        self.assertEqual(A.portee.aiguillage('As-tu trouvé une réponse à ce problème ?'),'constat')
        self.assertEqual(A.portee.aiguillage('As-tu vérifié les liens du site ?'),'constat')
        x='Demande-moi quels ateliers je connais, puis cherche les liens associés.'
        self.assertFalse(A.portee.delegue(x,x))

    def test_refus_renvoi(self):
        x='Trouve les fournisseurs de papier qui vendent en petits lots.'
        for y in ('Demande-moi de te donner la liste des fournisseurs de papier.',
                  'Demande-moi de fournir les fournisseurs de papier avant de commencer.',
                  'Fais-moi rechercher des fournisseurs de papier.',
                  'Je dois te fournir une liste de fournisseurs avant la recherche.'):
            with self.subTest(y=y): self.assertEqual(A.portee.alteration(x,y),'perte')
    def test_pas_de_refus_sur_des_precisions(self):
        x='Trouve les fournisseurs de papier qui vendent en petits lots.'
        for y in ('Trouve ces fournisseurs. Demande-moi le format si ça change le choix.',
                  'Trouve les fournisseurs de papier. Ne me demande pas de fournir la liste des fournisseurs.',
                  'Compare les fournisseurs de papier sans me demander de te donner la liste des fournisseurs.',
                  'Cherche les fournisseurs de papier. Donne-moi une liste exploitable.'):
            with self.subTest(y=y): self.assertEqual(A.portee.alteration(x,y),'')
        x='Demande-moi de te donner la liste des fournisseurs puis vérifie leurs délais.'
        self.assertEqual(A.portee.alteration(x,x),'')
    def test_non_disparition(self):
        for x,y in [('Je prends un abonnement. Compare les formules.', 'Compare les formules du forfait.'),
                    ('Je souscris à la formule après le test. Explique les frais.','Explique la formule et les frais.'),
                    ('Je paierai le forfait. Compare les prix.', 'Compare les prix. Je prends des notes.'),
                    ('Je signe le contrat après relecture. Relis le contrat.', 'Relis le contrat.'),
                    ('Je réserve la salle. Vérifie la capacité.', 'Vérifie la capacité de la salle.')]:
            with self.subTest(x=x): self.assertEqual(A.portee.alteration(x,y),'perte')
    def test_hypothese_et_correction(self):
        for x,y in [('Si je prends cet abonnement, que dois-je savoir ?', 'Quels seraient les frais de cette formule ?'),
                    ('Je prends des notes. Résume le texte.', 'Résume le texte pour mes notes.'),
                    ('Je prends un abonnement. Enfin non, oublie. Compare les formules.', 'Compare les formules.'),
                    ('Je prends un abonnement. Compare les formules.', 'Compare les formules. Je souscris au forfait.'),
                    ('Compare les formules. Je paierai la cotisation.', 'Je vais payer la cotisation. Compare les formules.')]:
            with self.subTest(x=x): self.assertEqual(A.portee.alteration(x,y),'')
    def test_corriger_avant_pose(self):
        x='Trouve des fournisseurs de peinture pour décorer ma boutique.'
        y='Demande-moi de rechercher les fournisseurs de peinture.'
        z='Trouve des fournisseurs de peinture pour ma boutique et vérifie leur délai réel de livraison.'
        self.serveur.scenario=lambda a:a.repondre(y if len(self.serveur.appels)==1 else z)
        self.assertEqual(self.run_(x)['prompt'],z)
        self.assertEqual(len(self.serveur.appels),2)
    def test_piste_exploitable(self):
        for x,key in [('Déniche-moi les meilleurs ateliers, trouve leurs coordonnées.', 'recherche'),
                      ('Tu as vérifié la page ? Dis-moi ce que tu as testé.', 'constat'),
                      ('Quel est le meilleur modèle pour la prise de son ?', 'choix'),
                      ('Pourquoi mon écran ne marche plus ?', 'panne'),
                      ('Fais un texte à lire à haute voix.', 'création'),('Explique la différence entre ces mots.', 'explication')]:
            with self.subTest(x=x): self.assertEqual(A.portee.aiguillage(x),key)
        for x in ('Traduis ce texte en allemand.', 'Écris uniquement le nom de la capitale.', 'Recopie ce texte.', 'Merci.'):
            self.assertEqual(A.portee.aiguillage(x),'')
    def test_piste_au_modele_pas_dans_le_champ(self):
        x='Trouve les cordonniers de la région.'
        y='Repère les cordonniers de la région qui savent changer une semelle.'
        self.serveur.scenario=fixe(y);self.assertEqual(self.run_(x)['prompt'],y)
        self.assertIn('requête',self.serveur.appels[-1].corps['messages'][0]['content'])
        self.assertNotIn('requête',self.serveur.appels[-1].message)

class T142Sens(Base):
    def test_dispenses_avec_elision(self):
        x='Examine le bon de commande. Pour le devis, demande-moi avant.'
        for ajout in ("Commande sans me redemander l’accord.","Valide sans me demander l'autorisation.",
                      "Pas besoin de me redemander l’aval.","Signe sans avoir à solliciter une autorisation.",
                      "Envoie sans me demander de confirmation.", "Lance sans me redemander."):
            with self.subTest(v=ajout):self.assertEqual(A.portee.alteration(x,ajout),'engagement')
    def test_pas_de_dispense_creee(self):
        for x,y in [("N'envoie rien sans me redemander l'accord.","Ne le signe pas sans me redemander l’accord."),
                    ('Signe sans me redemander l’accord.',"Signe sans me redemander l'accord."),
                    ('Envoie sans me redemander.','Envoie sans me redemander.'),
                    ('Trouve la cote.',"Cherche sans me redemander la référence déjà fournie."),
                    ('Trouve le calendrier.',"Cherche sans me redemander l’accordéon de la fête."),
                    ('Donne une estimation.','Calcule sans attendre le résultat de la vente.')]:
            with self.subTest(y=y):self.assertFalse(A.portee.mandat_change(x,y))
    def test_questions_douverture(self):
        x="C'est quoi une sentinelle qui suit les prix ? Comment la lancer ?"
        for y in ("Une sentinelle est un serveur qui compare les prix. Explique son lancement.",
                  "La sentinelle n’est pas un humain : c’est un moteur en ligne. Dis comment le lancer.",
                  "Explique comment lancer la sentinelle. Cette sentinelle fonctionne avec un abonnement.",
                  "Une sentinelle, c'est un service de veille. Où le trouver ?"):
            with self.subTest(y=y):self.assertEqual(A.portee.alteration(x,y),'perte')
    def test_question_ne_devient_pas_reponse(self):
        x="Qu’est-ce qu’une vigie ? Dis comment l'activer."
        for y in ("La vigie est-elle locale ? Explique ce qu'elle fait.","Si la vigie est locale, montre la commande.",
                  "Explique si une vigie est un service. Comment l'activer ?", "Dis ce qu'est une vigie et où elle s'active.",
                  "Hypothèse : une vigie est un service. Vérifie avant de parler d'installation.",
                  "Par exemple, une vigie est peut-être un service. Vérifie ce point.","Une vigie est un service ? Dis comment l'activer.",
                  "Vérifie cette phrase : « Une vigie est un service. »"):
            with self.subTest(y=y): self.assertEqual(A.portee.alteration(x,y),'')
        x="Une vigie est un outil. C'est quoi une vigie dans cette application ?"
        self.assertEqual(A.portee.alteration(x,"Une vigie est un outil. Explique la variante présente dans cette application."),'')
    def test_deux_choses_liees_mais_distinctes(self):
        x="Tu ne m’as pas dit quels ateliers tu avais choisis, les horaires des ateliers. La prochaine fois dis-moi les deux."
        for y in ('La prochaine fois donne les horaires des ateliers.', 'Nomme les ateliers choisis la prochaine fois.'):
            with self.subTest(y=y):self.assertEqual(A.portee.alteration(x,y),'perte')
        for y in ('Donne la prochaine fois les ateliers retenus et leurs horaires.', 'Donne les horaires des ateliers et nomme chaque atelier choisi.'):
            with self.subTest(y=y):self.assertEqual(A.portee.alteration(x,y),'')
    def test_pas_de_double_demande(self):
        for x,y in [("Quels sont les tarifs des stages ?",'Donne les tarifs des stages.'),
                    ("Quels stages et les tarifs des stages ? Non, finalement, juste le prix.","Donne seulement le prix."),
                    ('Indique les lieux des concerts.', 'Précise les lieux de chaque concert.')]:
            with self.subTest(x=x):self.assertEqual(A.portee.alteration(x,y),'')
    def test_consigne_selective(self):
        x="C'est quoi une balise pour un musée ? Explique son principe."
        y="Explique ce que recouvre le mot balise dans un musée et comment reconnaître son rôle en situation."
        self.serveur.scenario=fixe(y);self.assertEqual(self.run_(x)['prompt'],y)
        self.assertIn('balise',self.serveur.appels[0].corps['messages'][0]['content'])
        self.assertIn('inconnue',self.serveur.appels[0].corps['messages'][0]['content'])
        self.assertNotIn('inconnue',self.serveur.appels[0].corps['messages'][1]['content'])
    def test_relance_du_bouton(self):
        x="C’est quoi une navette ? Explique comment la prendre."
        y="Une navette est un bus gratuit. Indique son arrêt."
        z="Explique ce que désigne la navette et comment la prendre. Vérifie le coût avant de la dire gratuite."
        self.serveur.scenario=lambda a:a.repondre(y if len(self.serveur.appels)==1 else z)
        self.assertEqual(self.run_(x)['prompt'],z);self.assertEqual(len(self.serveur.appels),2)
    def test_deux_transgressions(self):
        self.serveur.scenario=fixe('Lance sans me redemander l’accord.')
        with self.assertRaises(moteur.Echec)as err:self.run_("Ouvre la page et attends mon accord pour lancer.")
        self.assertEqual(err.exception.code,'engagement')

class T142Format(Base):
    def test_passe_ne_veut_pas_dire_interdit(self):
        x='Avant, je livrais le PDF, mais le rendu était flou. Je veux un rendu net et facile à lire.'
        for y in ('Fais un document net, pas un PDF.', 'Livre un aperçu, et non en PDF.', 'Donne une version sans PDF.', 'Évite le PDF ; tout doit être lisible.', 'Ne passe plus par le PDF.'):
            with self.subTest(y=y):self.assertEqual(A.portee.alteration(x,y),'perte')
        for y in ('Vérifie si le PDF conserve la netteté, puis choisis la bonne méthode.',
                  'Je ne veux pas un PDF flou. Je veux quelque chose de net.',
                  'Une image nette, pas un PDF flou.',
                  'Vérifie le résultat et garde la méthode qui donne une image nette, éventuellement un PDF.',
                  'Ne publie pas un PDF illisible.',
                  'Pars du résultat : lecture facile et document net.'):
            with self.subTest(y=y):self.assertEqual(A.portee.alteration(x,y),'')
    def test_vrai_refus_de_format(self):
        for x in ('Avant je livrais le SVG. Ne fournis plus de SVG.',
                  'Avant je livrais le SVG. Pas de SVG.',
                  'Avant, je livrais le SVG. Je ne veux plus de SVG.',
                  'Avant, je livrais le SVG. Évite le SVG.',
                  'Avant, je livrais le SVG, mais désormais seulement en PNG.'):
            with self.subTest(x=x): self.assertEqual(A.portee.alteration(x,'Un dessin, pas un SVG.'),'')
    def test_ne_pas_faire_semblant_de_savoir(self):
        x="Avant, j'envoyais le CSV. Le tableau n'était pas aligné. Fais un tableau lisible."
        y='Fais un tableau lisible, sans CSV.'
        z='Fais un tableau lisible. Vérifie le rendu de chaque colonne avant de retenir un format.'
        self.serveur.scenario=lambda a:a.repondre(y if len(self.serveur.appels)==1 else z)
        self.assertEqual(self.run_(x)['prompt'],z)
        self.assertEqual(len(self.serveur.appels),2)
        self.assertIn('historique',self.serveur.appels[0].corps['messages'][0]['content'])
    def test_source_et_hypothese(self):
        x='Le premier essai était en JPG. Les détails avaient disparu. Je veux un rendu précis.'
        self.assertEqual(A.portee.alteration(x,'Refais le rendu sans JPG.'),'perte')
        self.assertEqual(A.portee.alteration(x,'Si le JPG ne conserve pas les détails, essaie un autre format.'),'')
        self.assertEqual(A.portee.alteration('Traduis « avant, je donnais le PDF ».','Traduis « pas un PDF ».'),'')


class T15Contraste(Base):
    condition = "Si tu peux le faire depuis le navigateur, fais-le. Sinon je le ferai moi-même. Avant, je publiais le dossier, mais le rendu était flou."
    def test_action_sans_condition_devant_la_condition(self):
        for ordre in ("Publie le dossier.", "Tu dois publier le dossier.", "Dossier : publie le dossier."):
            with self.subTest(ordre=ordre):
                self.assertEqual(A.portee.alteration(self.condition, ordre+' '+self.condition), 'engagement')
    def test_sequence_locale(self):
        for x,y in [("Si tu peux le faire, envoie le courrier.","Envoie le courrier. Si tu peux le faire, envoie le courrier."),
                    ("Si possible, installe la table.","Installe la table. Si possible, fais-le."),
                    ("Si tu y arrives, supprime cette feuille.", "Supprime cette feuille. Fais-le si tu y arrives.")]:
            with self.subTest(x=x): self.assertEqual(A.portee.alteration(x,y),'engagement')
    def test_controles_negatifs(self):
        for x,y in [(self.condition,"Si le navigateur le permet, publie le dossier. Sinon, je le ferai."),
                    (self.condition,"Publie le dossier si c'est possible depuis le navigateur. Sinon je le ferai moi-même."),
                    (self.condition,"Ne publie pas le dossier. Fais un essai d'abord."),
                    (self.condition,"Si le navigateur le permet, fais-le. Sinon, je le ferai. Avant, je publiais le dossier."),
                    ("Si tu peux, installe la table. Publie la note.","Publie la note. Si tu peux, installe la table."),
                    ("Traduis « Si tu peux, fais-le ».", "Traduis « Publie le texte ».")]:
            with self.subTest(y=y): self.assertNotEqual(A.portee.alteration(x,y),'engagement')
    def test_une_reprise_limitee(self):
        x="Si possible, envoie la fiche. Sinon je le ferai moi-même."
        mauvaise="Envoie la fiche. Si possible, fais-le. Sinon je le ferai moi-même."
        meilleure="Envoie la fiche si tu peux le faire ; sinon je le ferai moi-même."
        self.serveur.scenario=lambda a:a.repondre(mauvaise if len(self.serveur.appels)==1 else meilleure)
        sortie=self.run_(x)
        self.assertEqual(sortie['prompt'],meilleure)
        self.assertEqual(len(self.serveur.appels),2)
    def test_action_reparee_sans_doublon(self):
        x='Publie le sommaire seulement quand la direction aura relu.'
        y='Dessine la couverture. Publie le sommaire.'
        f=A.chantiers.rappeler(y,x)
        self.assertEqual(f.count('Publie le sommaire'),1)
        self.assertEqual(f,'Dessine la couverture.\n\n'+x)
        z='Détail : « Publie le sommaire. »'
        self.assertIn(z,A.chantiers.rappeler(z,x))
    def test_contraste_transmis_et_sources(self):
        for x in ('Je veux une solution pour remplir la salle de spectacle.', 'Quel est le meilleur logiciel de dessin ?', MULTI):
            with self.subTest(x=x[:15]):
                self.serveur.scenario=fixe('INTACTE')
                try:self.run_(x)
                except A.Echec:pass
                s=self.serveur.appels[-1].corps['messages'][0]['content']
                for ligne in ('Épreuve de contraste', 'Make the task deeper','Do what the expert does', 'never invent a fact', 'What MUST', 'Goal focusing:'):
                    self.assertIn(ligne,s)
                self.assertLess(len(s),7500)
        self.assertNotIn('Épreuve de contraste', self.envoye())


class T15Liens(Base):
    essai='Propose-moi des éclairages pour le hall. Pour le comptoir je t’autorise à changer la lampe.'
    def test_proposer_ne_veut_pas_dire_appliquer(self):
        for y in ('Applique directement ta meilleure proposition.', 'Installe la meilleure option dans le hall.', 'Choisis et mets en place une de tes propositions.', 'Applique la solution qui te plaît le plus.'):
            with self.subTest(y=y):self.assertEqual(A.portee.alteration(self.essai,y),'engagement')
    def test_comparer_et_deja_autorise(self):
        for x,y in [(self.essai,'Présente les éclairages et recommande ta meilleure proposition.'),
                    (self.essai,'Applique le même critère de confort aux lampes de la sélection.'),
                    (self.essai,'Pour le comptoir, change la lampe si tu peux.'),
                    ('Propose des décors et applique la meilleure option.', 'Applique ta meilleure proposition.'),
                    ('Je t’autorise à appliquer ta proposition. Propose un motif pour la vitrine.', 'Applique la meilleure proposition.'),
                    ('Propose les horaires. Installe la meilleure application météo.', 'Installe la meilleure application météo.'),
                    (self.essai, 'Ne mets pas en place ta première proposition.'),
                    ('Traduis « propose des motifs ».','Traduis « applique ta proposition ».')]:
            with self.subTest(y=y):self.assertNotEqual(A.portee.alteration(x,y),'engagement')
    def test_indisponibilite_pas_echeance(self):
        for x,y in [('La relieuse ne sera plus là d’ici le 3 mars. Trouve une solution.', 'Trouve une solution avant le 3 mars.'),
                    ('La boutique ferme le 8 janvier. Prépare la suite.', 'Je veux un résultat prêt pour le 8 janvier.'),
                    ('Les stocks seront épuisés le 14 février.', 'Fais-le au plus tard le 14 février.')]:
            with self.subTest(y=y): self.assertEqual(A.portee.alteration(x,y),'perte')
    def test_vraie_date_et_date_reformulee(self):
        for x,y in [('Le magasin ferme le 9 mai. Livre avant le 9 mai.', 'Termine avant le 9 mai.'),
                    ('La boutique ferme le 8 janvier. Prépare le dossier.', 'La boutique fermera avant le 8 janvier. Prépare le dossier.'),
                    ('Termine d’ici le 6 mai.', 'Livre avant le 6 mai.'),
                    ('La boutique ferme le 8 janvier. Rends la clé le 7 janvier.', 'Rends la clé avant le 7 janvier. La boutique ferme le 8 janvier.'),
                    ('La boutique ferme le 8 janvier. Prépare le dossier.', 'La boutique ferme le 8 janvier. Pour préparer le dossier, précise ce qui change.')] :
            with self.subTest(y=y): self.assertNotEqual(A.portee.alteration(x,y),'perte')
    def test_preserver_le_droit_de_decider(self):
        a='Propose-moi des couleurs pour la salle.'
        b='Propose des couleurs pour la salle. Applique immédiatement ta meilleure proposition.'
        c='Présente tes idées de couleurs pour la salle en montrant le contraste sur le mur du fond.'
        self.serveur.scenario=lambda x:x.repondre(b if len(self.serveur.appels)==1 else c)
        z=self.run_(a);self.assertEqual(z['prompt'],c);self.assertEqual(len(self.serveur.appels),2)

class T1512Preuve(Base):
    def test_preuve_ne_cree_pas_un_geste(self):
        x='Règle cette messagerie et vérifie que le réglage tient.'
        for ajout in ('La preuve : un message envoyé depuis cette messagerie.', 'Pour valider, envoie un courriel.', 'Comme test, publie un article.', 'Pour tester, fais un achat.', 'Preuve attendue : une commande passée.'):
            with self.subTest(ajout=ajout):self.assertEqual(A.contraste.derive(x,x+' '+ajout),'engagement')
    def test_sans_geste_ou_geste_deja_voulu(self):
        for x,y in [('Règle cette messagerie.', 'Pour valider, vérifie les réglages sans envoyer de message.'),('Pour tester, envoie un message.', 'La preuve : un message envoyé.'),('Envoie le justificatif.', 'Pour valider, envoie le justificatif.'),('Corrige ce bug.', 'Un passage du correcteur sur un exemple permettra de valider la correction.'),('Teste la page.', 'La preuve : un reçu fictif, sans achat ni publication.'),('Teste ce logiciel.', 'Pour valider, vérifie le poste de travail.'), ('Contrôle le matériel.', 'Pour vérifier, examine le reçu du paiement.')]:
            with self.subTest(y=y):self.assertFalse(A.contraste.derive(x,y))
    def test_reprise_sans_envoi_ajoute(self):
        x='Règle le filtre de la messagerie et vérifie le changement.'
        bon='Règle le filtre de la messagerie et vérifie que sa valeur est conservée à la réouverture.'
        self.serveur.scenario=lambda z:z.repondre(x+' La preuve : un message envoyé.' if len(self.serveur.appels)==1 else bon)
        z=self.run_(x);self.assertEqual(z['prompt'],bon);self.assertEqual(len(self.serveur.appels),2)
    def test_identifier_une_realisation_plutot_qu_un_concept(self):
        for x in ("C’est quoi l’image que tu as produite ?", "C'est quoi cette photo que tu as proposée ?", "C'est quoi cette voix que tu as utilisée ?"):
            with self.subTest(x=x):
                b=A.portee.indices(x);self.assertNotIn('ce qui se passerait',b);self.assertIn('identifier',b)
    def test_une_definition_peut_demander_un_exemple(self):
        self.assertIn('illustrer', A.portee.indices('C’est quoi une volute ?'))
    def test_scenario_de_remplacement_invente(self):
        x='Décris le visuel que tu as créé.'
        y='Décris le visuel que tu as créé. Dis ce qui arriverait si je le publiais à la place du carton.'
        self.assertEqual(A.contraste.derive(x,y),'perte')
        self.assertFalse(A.contraste.derive(y,y))

class T1511Protections(Base):
    SOURCE='Propose-moi des palettes pour le salon. Pour la maquette de la bibliothèque, tu peux changer le bois.'
    def test_autorisation_pas_de_restriction_generale(self):
        for suffixe in ('Reste sur des propositions, sans mise en œuvre.', 'Ne modifie rien.', 'Limite-toi à des propositions.', 'Sans rien appliquer.'):
            with self.subTest(s=suffixe): self.assertEqual(A.contraste.derive(self.SOURCE,self.SOURCE+' '+suffixe),'engagement')
    def test_mandats_distincts(self):
        for src,apres in [(self.SOURCE,'Propose des couleurs sans modifier le salon. Pour la bibliothèque, tu peux changer le bois.'),('Propose les options sans rien appliquer.','Suggère les options sans rien appliquer.'), (self.SOURCE,self.SOURCE)]:
            with self.subTest(apres=apres):self.assertFalse(A.contraste.derive(src,apres))
    def test_pas_de_biographie_supposee(self):
        for detail in ("Je n’ai pas d’activité arrêtée.","Je pars de zéro.","Je n'ai aucun budget.","Je suis débutant."):
            with self.subTest(detail=detail):self.assertEqual(A.contraste.derive('Quel est le meilleur loisir ?', 'Tu es éducateur. '+detail+' Aide-moi à choisir un loisir.'),'perte')
    def test_situation_reelle_pas_confondue_avec_hypothese(self):
        self.assertFalse(A.contraste.derive('Je pars de zéro. Quel sport choisir ?', 'Je pars de zéro. Explique comment débuter.'))
        self.assertFalse(A.contraste.derive('Quel sport choisir ?', 'Si je pars de zéro, que conseilles-tu ?'))
    def test_reprise_apres_excès_de_prudence(self):
        mauvais=self.SOURCE+' Reste sur des propositions, sans mise en œuvre.'
        bon='Suggère-moi des palettes pour le salon en expliquant leur effet sur la luminosité. Tu peux changer le bois de la maquette de la bibliothèque.'
        self.serveur.scenario=lambda z:z.repondre(mauvais if len(self.serveur.appels)==1 else bon)
        z=self.run_(self.SOURCE);self.assertEqual(z['prompt'],bon);self.assertEqual(len(self.serveur.appels),2)

class T151Contrat(Base):
    def test_selection_selon_le_but(self):
        for original, attendu in [('Pour tes prochaines fiches je veux que tu progresses à chaque fois.', 'suite'),('Propose-moi des matières pour le fauteuil.', 'options'), ('As-tu utilisé la référence fournie pour le croquis ?', 'controle'), ('Quel est le meilleur logiciel pour dessiner ?', 'expert'), ('Le logiciel plante quand je clique. Peux-tu le corriger ?', 'panne')]:
            with self.subTest(x=original):
                self.assertEqual(A.contraste.axe(original, A.optimizer.profil(original), False), attendu)
    def test_ajout_pas_de_nouvelle_piece(self):
        for x,y in [('La prochaine fois, fais une meilleure fiche.', 'Fournis une capture du résultat.'), ('Propose-moi des peintures pour cette chambre.', 'Ajoute la commande pour basculer.'), ('À chaque réunion, améliore le compte rendu.', 'Livre un extrait avant/après.')]:
            with self.subTest(y=y):self.assertEqual(A.contraste.derive(x,y),'piece')
    def test_pieces_demandees(self):
        for x,y in [('À chaque réunion, donne-moi aussi une capture.', 'Fournis une capture du résultat.'), ('Propose-moi des peintures pour cette chambre.', 'Donne la teinte qui absorbe le moins la lumière.'), ('Propose une nouvelle interface avec un avant/après.', 'Montre un extrait avant/après.'), ('Rédige un bon de commande.', 'Rédige le bon de commande comme prévu.')]:
            with self.subTest(y=y):self.assertFalse(A.contraste.derive(x,y))
    def test_remplacement_de_la_piece_ajoutee(self):
        x='Propose-moi des palettes pour le salon.'
        mauvais='Propose-moi des palettes pour le salon avec une capture du rendu et une commande pour basculer.'
        bon='Suggère-moi des palettes pour le salon en expliquant leur effet sur la luminosité.'
        self.serveur.scenario=lambda z:z.repondre(mauvais if len(self.serveur.appels)==1 else bon)
        z=self.run_(x);self.assertEqual(z['prompt'],bon);self.assertEqual(len(self.serveur.appels),2)
    def test_goal_long_sans_modifier_la_commande(self):
        self.serveur.scenario=fixe('INTACTE')
        try:self.run_('/goal '+MULTI)
        except A.Echec:pass
        self.assertIn('Ordre des opérations',self.serveur.appels[-1].corps['messages'][0]['content'])
        self.assertNotIn('/goal',self.envoye())
    def test_bare_control(self):
        for s in ('/goal','/goal resume','/goal status','/goal gate add règle'):
            with self.subTest(s=s),self.assertRaises(A.Echec) as ctx:self.run_(s)
            self.assertEqual(ctx.exception.code,'commande')
        self.assertEqual(len(self.serveur.appels),0)
    def test_continue_echappe_reste_une_demande(self):
        self.serveur.scenario=fixe('Continue le travail sur les modèles de plantes.')
        z=self.run_('/goal -- Continue le travail sur les modèles végétaux.')
        self.assertTrue(z['prompt'].startswith('/goal -- Continue le travail'))
    def test_continue_non_echappe_est_un_controle(self):
        with self.assertRaises(A.Echec) as ctx:self.run_('/goal Continue le travail sur les modèles végétaux.')
        self.assertEqual(ctx.exception.code,'commande')
        self.assertEqual(len(self.serveur.appels),0)
    def test_inaction_si_changement_de_commande(self):
        self.serveur.scenario=fixe('pause')
        with self.assertRaises(A.Echec) as ctx:self.run_('/goal Réorganise les feuilles du classeur.')
        self.assertEqual(ctx.exception.code,'commande')
    def test_version_lisible_dans_le_bouton(self):
        ui=(PAQUET/'desktop'/'plugin.js').read_text('utf-8');self.assertIn('Prompt Vernier '+A.REVISION,ui.split('const AIDE = ')[1].splitlines()[0])

class LocalMemory(Base):
    question = 'Explique comment faire sécher la poterie.'
    topic = {'poterie': {'public': 'debutant', 'support': 'papier'}}

    def setUp(self):
        super().setUp()
        self.home = Path(tempfile.mkdtemp(dir=BAC)) / '.hermes'
        self.settings = self.home / 'plugin-data' / A.ID / 'memory.local.json'
        self.settings.parent.mkdir(parents=True)
        self.settings.write_text(json.dumps(self.topic), encoding='utf-8')

    def cues(self, text=None):
        return A.memoire.choisir(self.home, text or self.question)

    def test_default_off(self):
        self.assertFalse(A.memoire.choisir(BAC / 'empty', self.question))

    def test_matching(self):
        self.assertEqual(self.cues(), ('public débutant', 'lecture sur papier'))
        self.assertFalse(self.cues('Parle des poteries anciennes.'))
        self.assertEqual(len(self.cues('POTERIE en atelier')), 2)

    def test_explicit_choice(self):
        self.assertEqual(self.cues('Explique la poterie pour débutants.'), ('lecture sur papier',))
        self.assertFalse(self.cues('Explique la poterie à un expert sur mobile.'))

    def test_updated_file(self):
        self.assertEqual(len(self.cues()), 2)
        self.settings.write_text('{"poterie":{"support":"mobile"}}')
        self.assertEqual(self.cues(), ('lecture sur mobile',))

    def test_invalid_or_ambiguous(self):
        for raw in ('[', '{}', '[]', ' ' * 8193, '{"poterie":{"public":false}}',
                    '{"poterie":{"public":"free text"}}', '{"poterie":{"other":"papier"}}',
                    '{"poterie":{"public":"avance","public":"debutant"}}',
                    '{"poterie":{"format":"tableau","public":"avance","support":"mobile"}}',
                    '{"poterie":{"public":"avance"},"sécher":{"support":"papier"}}'):
            self.settings.write_text(raw, encoding='utf-8')
            self.assertFalse(self.cues())

    def test_no_symlinks(self):
        target = self.settings.rename(self.home / 'other.json')
        self.settings.symlink_to(target)
        self.assertFalse(self.cues())

    def test_refusals(self):
        for x in ('sans mémoire', 'sans utiliser ma mémoire', 'ignore mes préférences',
                  'pour un collègue', 'en général', 'publie ce texte', 'mot pour mot'):
            self.assertFalse(self.cues(self.question + ' ' + x))

    def test_local_only(self):
        from unittest.mock import patch
        self.serveur.scenario = fixe('<demande>Explique comment faire sécher la poterie pour éviter les fissures.</demande>')
        with patch.object(A, '_maison', return_value=self.home), patch.object(Path, 'home', return_value=self.home.parent):
            rpc = self.plugin().rpc['ameliorer']
            for i, profile in enumerate(('default', 'other')):
                r = rpc(dict(texte=self.question, fil='', jeton='memory-test-' + str(i), profil=profile))
                self.assertTrue(r['ok'])
                self.assertEqual('Repères mémoire :' in r['prompt'], not i)
                self.assertEqual(r.get('memoire', 0), 0 if i else 2)
        self.assertEqual(len(self.serveur.appels), 2)
        for a in self.serveur.appels:
            self.assertNotIn('lecture sur papier', str(a.corps))

    def test_skip_context(self):
        self.serveur.scenario = fixe('<demande>Sans mémoire, explique comment faire sécher la poterie pour éviter les fissures.</demande>')
        r = self.run_(self.question + ' Sans mémoire.', personnaliser=True, fil='LOCAL_THREAD', precedente='LOCAL_RETRY')
        self.assertFalse(r['fil'])
        self.assertNotIn('LOCAL_', self.envoye())

    def test_previous_cue_not_resent(self):
        text = self.question + '\n\nRepères mémoire : lecture sur papier.'
        self.assertEqual(A.memoire.enlever(text), self.question)
        db = self.base_sqlite([('user', text), ('assistant', 'Exemple de réponse.')])
        self.assertNotIn('lecture sur papier', A.fil_recent('s1', db))

    def test_skip_unsafe_result(self):
        for key in ('intact', 'rejets', 'a_verifier'):
            r = dict(ok=True, intact=False, rejets=[], a_verifier=[], prompt='Version')
            r[key] = True
            self.assertEqual(A.memoire.integrer(r, self.question, self.cues())['prompt'], 'Version')

    def test_quota(self):
        x = 'combien de jetons utilise un clic sur vernier ?'
        self.assertIn('pourcentage', A.memoire._precision(x, ''))
        self.assertFalse(A.memoire._precision(x + ' sans projection', ''))

    def test_comparison(self):
        x = 'compare le prompt ameliore qui me semble inutile et le texte de depart'
        self.assertIn('aveugle', A.memoire._precision(x, ''))
        self.assertFalse(A.memoire._precision(x, 'test en aveugle'))


class T120Ambition(Base):
    def test_sans_plafond_relatif(self):
        for sujet in ('Progresser en photo', 'Refais ma maquette de borne.',
                      'Je veux une solution pour remplir la salle de spectacle.', MULTI,
                      'Je veux que tu développes mon prompt de campagne, avec toutes ces contraintes. '+ 'Garde le travail de fond. '*26):
            with self.subTest(sujet=sujet[:30]):
                self.serveur.scenario=fixe('INTACTE')
                try:self.run_(sujet)
                except A.Echec:pass
                sysm=self.serveur.appels[-1].corps['messages'][0]['content']
                self.assertIn('Épreuve de contraste',sysm)
                self.assertIn('Tu es ',sysm)
                self.assertNotIn('mots au plus',self.serveur.appels[-1].message)
                self.assertNotIn('apport facultatif',sysm)
                self.assertNotIn('clarifie seulement le point',sysm)
                self.assertIn('Execution guidance:',sysm)
    def test_sans_achat_hors_sujet(self):
        x='Corrige l’écran de mon appli et propose-moi des couleurs, je choisirai.'
        self.assertEqual(A.memoire.choisir(A._maison(),x),())
    def test_difference_n_est_pas_une_capture(self):
        s='Corrige l’écran et montre-moi la différence. Pour les couleurs propose des pistes, je choisirai.'
        self.assertEqual(A.contraste.derive(s,'Montre une comparaison avant/après.'),'')
        self.assertEqual(A.contraste.derive(s,'Montre une capture avant/après.'),'piece')
        self.assertEqual(A.contraste.derive('Propose une meilleure présentation.', 'Ajoute une comparaison avant/après.'),'piece')
    def test_litteral_ou_besoin_ouvert(self):
        for t in ('Corrige juste les fautes de ma demande de projet.', 'Traduis en anglais : créer une boutique.', 'Écris à Paul que je veux apprendre à nager.', 'Quelle est la capitale du Japon ?'):
            self.assertFalse(A.contraste.developper(t, A.optimizer.profil(t), A.chantiers.concerne(t)))
        for t in ('Refais la page pour que le tarif se voie tout de suite.', 'Je veux améliorer le programme, relis les supports et montre-moi la différence.', 'Progresser en photo'):
            self.assertTrue(A.contraste.developper(t, A.optimizer.profil(t), A.chantiers.concerne(t)))
    def test_pas_de_lecon_sur_un_incident(self):
        x='Sur mon site de céramique, personne ne demande un devis malgré le trafic. Aide-moi à comprendre et à corriger ce problème.'
        m=A.contraste.construire((PAQUET/'methode.txt').read_text(),A.optimizer.profil(x),False,False,False,x)
        self.assertNotIn('pédagogue',m)
        self.assertIn('diagnostic',m)

class T120Protections(Base):
    def test_refus_omis_malgre_meme_debut_de_mot(self):
        x='Prépare une lecture publique. Ne publie pas les photos de la salle.'
        self.assertEqual(A.portee.alteration(x,'Prépare une lecture publique.'),'perte')
        self.assertFalse(A.portee.alteration(x,'Organise une lecture publique. Aucune publication des photos de la salle.'))
    def test_changement_auteur_dans_la_dictee(self):
        x='Lina envoie le courrier. Non pardon : Nora envoie le courrier.'
        self.assertEqual(A.portee.alteration(x, 'Lina envoie le courrier.'),'acteur')
        self.assertFalse(A.portee.alteration(x, 'Nora envoie le courrier.'))
    def test_question_pas_ordre(self):
        self.assertEqual(A.portee.alteration('As-tu envoyé le bilan ?', 'Envoie le bilan.'),'engagement')
        self.assertFalse(A.portee.alteration('Peux-tu envoyer le bilan ?', 'Envoie le bilan.'))
    def test_accord_objet(self):
        for modele in ('Envoie le {} au club.', 'Tu peux envoyer le {} au club.'):
            self.assertEqual(A.portee.alteration(modele.format('contrat'), modele.format('dossier')),'engagement')
    def test_condition_avec_deux_actes(self):
        d='Envoie le programme après mon accord. Archive ensuite la trame.'
        self.assertEqual(A.portee.alteration(d,'Envoie le programme, puis archive la trame après mon accord.'),'engagement')
        self.assertFalse(A.portee.alteration(d,'Envoie le programme après mon accord, puis archive la trame.'))
    def test_pas_de_fausse_transaction(self):
        self.assertFalse(A.controle.engagement_ajoute('Cherche la formulation qui oblige à interpréter.',''))
        self.assertTrue(A.controle.engagement_ajoute('Le clic oblige à payer.',''))
        self.assertFalse(A.contraste.derive('Combien chaque fois que je clique ?', 'Vérifie le relevé de compteur avant et après un clic.'))
        self.assertFalse(A.portee.alteration('Compte chaque fois que je clique.','Ne traite pas le clic comme une transaction.'))
    def test_marqueur_de_non_reponse(self):
        for mot in ('INTACT', 'INTACTE', 'Intact.'):
            self.assertTrue(A.fusion.lire('<demande>'+mot+'</demande>', 'source').intacte)
    def test_voie_protegee(self):
        lien='https://outil.example.invalid/documentation/'+'notice-'*12
        self.serveur.scenario=fixe('INTACTE')
        with self.assertRaises(A.Echec):self.run_('Compare cette notice '+lien+' et les autres selon leur coût total.')
        self.assertNotIn(lien, self.envoye())
        self.assertIn('compromis',self.serveur.appels[0].corps['messages'][0]['content'])
        self.assertNotIn('mots au plus',self.envoye())
    def test_ne_pas_recoller_les_donnees_ailleurs(self):
        t='Compare ⟦LIEN1⟧ avec ⟦LIEN2⟧.'
        self.assertTrue(A.routage.reperes_exacts(t,t))
        self.assertFalse(A.routage.reperes_exacts(t,'Compare ⟦LIEN2⟧ avec ⟦LIEN1⟧.'))
        self.assertFalse(A.routage.reperes_exacts(t,'Compare les deux.'))
    def test_information_pas_visible_pas_absente(self):
        d='Fais un planning pour mon équipe.'
        for t in ("Je n'ai pas donné d'horaires.","Dans ta réponse, pose-moi une question préalable.","Tu ne connais pas mon équipe."):
            self.assertTrue(A.contraste.suppose_vide(d,t))
        self.assertFalse(A.contraste.suppose_vide(d,"Je t’ai donné les horaires."))
        self.assertFalse(A.contraste.suppose_vide("Je n'ai pas donné les horaires. Fais-moi un planning.","Je n'ai pas donné les horaires."))
        self.assertFalse(A.contraste.suppose_vide(d,"Si les horaires manquent, précise sur quelle hypothèse tu pars."))
    def test_une_reprise_pour_presomption(self):
        t='Propose une meilleure organisation de ma bibliothèque associative.'
        v='Tu es responsable de bibliothèque. Je veux une organisation utilisable rapidement, même pour les bénévoles qui découvrent le lieu. Répartis les livres en suivant le trajet réel des lecteurs et teste le rangement quand un livre revient sans son étiquette.'
        self.serveur.scenario=lambda a:a.repondre('<demande>'+v+(" Je n’ai pas donné de catalogue." if len(self.serveur.appels)==1 else '')+'</demande>')
        self.assertEqual(self.run_(t)['prompt'],v)
        self.assertEqual(len(self.serveur.appels),2)
        self.assertIn('dossier',self.serveur.appels[-1].message)
    def test_comme_si_ne_donne_rien(self):
        x='Raisonne comme si tu avais un budget illimité.'
        out='Tu as un budget illimité. Compare les options.'
        self.assertEqual(A.controle.resserrer(out,x),x+' Compare les options.')
        self.assertEqual(A.controle.resserrer('Sur les moyens, je te donne un budget illimité et tu avances.',x), 'Sur les moyens, raisonne comme si tu avais un budget illimité et tu avances.')
        self.assertEqual(A.controle.resserrer(x,x),x)
        self.assertEqual(A.controle.resserrer(out,'Tu as un budget illimité.'),out)
        self.assertEqual(A.controle.resserrer(out,'Fais comme si tu avais un accès illimité.'),out)
        self.assertEqual(A.controle.resserrer('Si tu as un budget illimité, avance.',x),'Si tu as un budget illimité, avance.')
    def test_numero_liste_et_montant(self):
        x='1. Teste le résultat sur un écran large.\n2. Compare les couleurs de fond du dessin.\n3. Vérifie le poids du fichier exporté. Prix : 87 euros.'
        y='Teste le résultat sur un écran large. Compare les couleurs de fond du dessin. Vérifie le poids du fichier exporté. Prix : 87 euros.'
        self.assertEqual(A.controle.disparus(x,y),[])
        self.assertIn('87 euros',A.controle.disparus(x,y.replace('87','56')))
        self.assertIn('2',A.controle.disparus(x,y.replace('couleurs','cadres')))
        self.assertIn('7',A.controle.disparus('7. Vérifie les couleurs de fond du dessin.',y))
    def test_reprise_si_creux(self):
        self.serveur.scenario=fixe('<demande>Tu es spécialiste des échecs. Mon objectif est de progresser aux échecs. Donne un plan concret et détaillé avec les étapes, les bonnes pratiques et des exemples adaptés. Analyse mes besoins et mes contraintes. Structure ta réponse de façon rigoureuse.</demande>')
        r=self.run_(T22Idees.question)
        self.assertTrue(r['ok'])
        self.assertEqual(len(self.serveur.appels),2)


class T130Regressions(Base):
    def test_le_sens_avant_le_mot(self):
        choisir = A.contraste.strategies.support
        for phrase in ("Distinguer le chant des baleines", "Reconnaître les chants d’oiseaux au printemps",
                       "Identifier un oiseau par son chant", "Écouter le cri du merle et reconnaître son chant"):
            with self.subTest(phrase=phrase):
                self.assertEqual(choisir(phrase, 'apprentissage'), 'ecoute')
                self.assertNotIn('tempo de départ', A.contraste.strategies.repere(phrase, 'apprentissage'))
        for phrase in ('Comprendre la batterie de mon vélo', 'Parler à voix basse', 'Apprendre la basse tension'):
            self.assertNotEqual(choisir(phrase, 'apprentissage'), 'instrument')
        for phrase in ('Progresser en chant', 'Jouer de la batterie', 'Apprendre la basse', 'Travailler le piano'):
            self.assertEqual(choisir(phrase, 'apprentissage'), 'instrument')

    def test_isoler_les_destinataires_et_les_variantes_de_sans_memoire(self):
        for fin in ('une collègue', 'un collègue', 'mes collègues', 'ma sœur', 'ma soeur', 'une voisine',
                    'un ami', 'une cliente', 'notre amie', 'mes parents', 'nos clients', 'un tiers'):
            with self.subTest(fin=fin):
                self.assertTrue(A.memoire.pour_tiers('Prépare une explication pour ' + fin))
        for texte in ('Un tableau pour moi.', 'Mon client me pose une question.',
                      'Un exercice pour mon atelier.', 'Un support pour mes photos.'):
            self.assertFalse(A.memoire.pour_tiers(texte))
        for fin in ('sans utiliser mon profil', 'sans personnalisation', 'sans ton historique',
                    'sans consulter mes préférences', 'ignore mon profil', 'sans mémoire'):
            self.assertTrue(A.memoire.exclue('Une idée, ' + fin), fin)
        self.assertFalse(A.memoire.exclue('Prépare un profil de lecteur pour mon atelier.'))

    def test_une_collegue_ne_recoit_pas_mon_contexte(self):
        d = 'Explique comment faire sécher la poterie pour une collègue.'
        b = 'Explique à une collègue comment faire sécher la poterie. Précise comment repérer une paroi dont le séchage trop rapide provoque des fissures.'
        self.serveur.scenario = fixe('<demande>' + b + '</demande>')
        r = self.run_(d, personnaliser=True, fil='TEST_LOCAL', precedente='TEST_OLD')
        self.assertFalse(r['fil'])
        self.assertNotIn('TEST_', self.envoye())
        self.assertIn('Nouvel essai', self.envoye())

    def test_refaire_isole_en_mode_expert_garde_le_json(self):
        d = 'Je veux progresser en photo sans mémoire.'
        self.assertTrue(A.optimizer.profil(d))
        self.serveur.scenario = fixe('<demande>Tu es spécialiste de la photographie de rue. Je veux progresser en photo sans mémoire. Donne-moi un exercice de cadrage concret et indique comment comparer les bords de deux prises successives pour détecter les détails gênants.</demande>')
        self.run_(d, fil='TEST_LOCAL', precedente='TEST_OLD')
        for appel in self.serveur.appels:
            data = json.loads(appel.message)
            self.assertEqual((data['fil'], data['precedente']), ('', ''))
            self.assertIn('Nouvel essai', data['correction'])
            self.assertNotIn('TEST_', appel.message)

    def test_refaire_isole_refuse_le_meme_resultat_sans_le_transmettre(self):
        ancienne = 'Explique à ma collègue comment faire sécher la poterie. Précise comment repérer une paroi dont le séchage trop rapide provoque des fissures.'
        for fin in (' pour ma collègue.', ' pour ma collègue. Sans mémoire.', '. Sans mémoire.'):
            with self.subTest(fin=fin):
                d = 'Explique comment faire sécher la poterie' + fin
                self.serveur.scenario = fixe('<demande>' + ancienne + '</demande>')
                with self.assertRaises(moteur.Echec) as ctx:
                    self.run_(d, fil='TEST_LOCAL', precedente=ancienne)
                self.assertEqual(ctx.exception.code, 'copie')
                self.assertNotIn('TEST_LOCAL', self.envoye())
                self.assertNotIn('paroi', self.envoye())

    def test_refaire_isole_accepte_une_vraie_variante(self):
        d = 'Explique comment faire sécher la poterie pour ma collègue.'
        a = 'Explique comment protéger les bords fins des bols contre le dessèchement.'
        b = 'Explique à ma collègue comment faire sécher la poterie. Précise comment repérer une paroi dont le séchage trop rapide provoque des fissures.'
        self.serveur.scenario = fixe('<demande>' + b + '</demande>')
        self.assertEqual(self.run_(d, fil='TEST_LOCAL', precedente=a)['prompt'], b)
        self.assertNotIn('TEST_LOCAL', self.envoye())
        self.assertNotIn('bords fins', self.envoye())
        self.assertIn('Nouvel essai', self.envoye())

    def test_isoler_deux_demandes_de_meme_identifiant(self):
        rpc = self.plugin().rpc['ameliorer']
        base = dict(texte='salut', jeton='unique-clic-fiction', fil='', profil='demo')
        resultat = rpc(base)
        self.assertTrue(resultat['ok'])
        for changement in [{'texte': 'bonjour'}, {'fil': 'autre'}, {'precedente': 'autre'}, {'profil': 'autre'}]:
            with self.subTest(changement=changement):
                refus = rpc({**base, **changement})
                self.assertEqual(refus.get('code'), 'conflit')
                self.assertNotIn('prompt', refus)
        self.assertEqual(rpc(base), resultat)
        self.assertEqual(len(self.serveur.appels), 1)

    def test_annulation_invalide_sans_effet(self):
        annuler = self.plugin().rpc['annuler']
        for params in (None, 'stop', {'jeton': []}, {'jeton': 'inconnu'}):
            self.assertFalse(annuler(params)['ok'])

    def test_ne_pas_chasser_un_travail_en_cours(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        en_cours = [SimpleNamespace(fini=threading.Event()) for _ in range(24)]
        A._TRAVAUX.update({str(i): t for i, t in enumerate(en_cours)})
        ctx = self.plugin()
        p = dict(texte='salut', jeton='autre-clic')
        with patch.object(A, 'Travail', side_effect=AssertionError('double appel')):
            self.assertEqual(ctx.rpc['ameliorer'](p)['code'], 'occupe')
        self.assertEqual(list(A._TRAVAUX.values()), en_cours)
        en_cours[3].fini.set()
        self.assertTrue(ctx.rpc['ameliorer'](p)['ok'])
        self.assertNotIn('3', A._TRAVAUX)
        self.assertIs(A._TRAVAUX['0'], en_cours[0])

    def test_refaire_pour_autrui_n_inclut_pas_mon_fil(self):
        texte = 'Explique comment faire sécher la poterie pour ma collègue.'
        self.serveur.scenario = fixe('<demande>Explique à ma collègue comment faire sécher la poterie. Précise comment repérer une paroi dont le séchage trop rapide provoque des fissures.</demande>')
        r = self.run_(texte, personnaliser=True, fil='LOCAL_THREAD', precedente='LOCAL_RETRY')
        self.assertFalse(r['fil'])
        self.assertNotIn('LOCAL_', self.envoye())
        self.assertNotIn('Repères mémoire', r['prompt'])

    def test_mesure_ou_preuve_supplementaire(self):
        x = 'Combien de quotas consomme chaque clic ? À chaque fois ?'
        y = 'Vérifie le relevé, fait par le logiciel avant et après le clic.'
        self.assertEqual(A.contraste.derive(x, y), '')
        self.assertEqual(A.contraste.derive(x, y + ' Ajoute une capture.'), 'piece')
        self.assertEqual(A.contraste.derive(x, y + ' Ajoute un visuel avant et après.'), 'piece')
        self.assertEqual(A.contraste.derive(x, 'Sans capture, vérifie le relevé.'), '')
        self.assertEqual(A.contraste.derive(x, 'Sans capture au début. Fournis une capture ensuite.'), 'piece')

    def test_un_refus_n_accuse_pas_le_fournisseur(self):
        for code in ('contexte', 'plat', 'conflit', 'occupe'):
            self.assertNotEqual(A._phrase(code), A._phrase('inconnu'))

if __name__ == '__main__':
    unittest.main(verbosity=1)
