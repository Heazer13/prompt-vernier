"""La fusion : un seul appel rend la demande réécrite, ses angles morts déjà en place, et le code trie.

Le modèle entoure chaque consigne qui vient de lui : <ajout quoi="piege" ancre="mots de la dictée">…</ajout>.
La balise disparaît toujours. La consigne, elle, ne reste que si elle s'appuie sur la dictée ou le fil, sans
chiffre, nom ou action que la personne n'a pas donnés. Sinon elle seule est retirée : la demande reste entière.
"""
from __future__ import annotations

import re
from typing import NamedTuple

from .controle import actes, nouveaux_nombres, engagement_ajoute
from .texte import _plat, nettoyer

ANGLES = ('heurt', 'piege', 'objection', 'metier', 'preuve', 'depart')
MOTS_AJOUT = 60
AJOUTS_MAX = 5
_AJOUT = re.compile(r'<ajout\b((?:[^>"]|"[^"]*")*)>([\s\S]*?)</ajout\s*>', re.I)
_BALISE = re.compile(r'</?ajout\b(?:[^>"]|"[^"]*")*>', re.I)
# Ce qui vaudrait pour n'importe quel sujet, ce qui renvoie du travail à la personne, ce qui force la main d'un lecteur.
_CREUX = re.compile(r"\b(?:(?:verifie|controle|relis|teste) (?:bien )?(?:tout\b|le tout\b|l['’]ensemble|les calculs\b|ton travail|avant de (?:rendre|livrer))|"
                    r"assure-toi que tout|sois (?:precis|exhaustif|clair|concis|rigoureux|professionnel)|n['’]hesite pas|de maniere (?:optimale|professionnelle))")
_QUESTION = re.compile(r"\b(?:demande[- ]moi|pose[- ]moi|interroge[- ]moi|dis[- ]moi si|attends (?:ma|mon)|avant de commencer|s['’]il te manque|si (?:tu as|une information))")
_FORCE = re.compile(r"\b(?:(?:termine|conclu[st]?|finis|cloture) (?:le |la |ton |ta |ce |cette )?(?:\w+ )?(?:par|sur|en|avec)|appel a l['’]action|call to action|"
                    r"par oui ou (?:par )?non|sous peine|ultimatum|dernier delai|exige[rsz]?)\b")


class Rendu(NamedTuple):
    demande: str
    ajouts: tuple = ()      # (genre, consigne) gardés, dans l'ordre du texte
    intacte: bool = False
    rejets: tuple = ()      # ('piege:nombre', …) : la raison, jamais le texte


def _mots(t: str) -> list[str]:
    return re.findall(r'\w+', _plat(t))


def ancree(ancre: str, source: str) -> bool:
    """Chaque citation d'appui est bien dans la source, à une élision près."""
    texte = ' ' + ' '.join(_mots(source)) + ' '
    morceaux = [_mots(m) for m in re.split(r'\||…|\.\.\.', ancre) if m.strip()]

    def presente(mots):
        n = min(len(mots), 3)
        return n >= 2 and any(f" {' '.join(mots[i:i + n])} " in texte for i in range(len(mots) - n + 1))
    return bool(morceaux) and all(presente(m) for m in morceaux)


def dictee_reprise(texte: str, source: str) -> bool:
    """Une phrase de la personne entourée par erreur : la retirer lui ferait perdre un mot."""
    pleins = [m[:5] for m in _mots(texte) if len(m) > 3]
    connus = {m[:5] for m in _mots(source)}
    return len(pleins) >= 3 and sum(m in connus for m in pleins) >= 0.75 * len(pleins)


def _raison(texte: str, ancre: str, source: str) -> str:
    plat, plat_source = _plat(texte), _plat(source)
    if engagement_ajoute(texte, source):
        return 'engagement'
    if actes(texte, source):
        return 'action'
    if nouveaux_nombres(texte, source):
        return 'nombre'
    if dictee_reprise(texte, source):
        return ''
    if not ancree(ancre, source):
        return 'ancre'
    if len(texte.split()) > MOTS_AJOUT:
        return 'long'
    if any(r not in source for r in re.findall(r'https?:\S+|@\w+', texte)):
        return 'repere'
    if any(_plat(n) not in plat_source for n in re.findall(r"(?<=[\wà-ÿ,;'’] )[A-ZÀ-Ý][\wà-ÿ-]{2,}", texte)):
        return 'nom'
    for nom, motif in (('creux', _CREUX), ('question', _QUESTION), ('force', _FORCE)):
        trouve = motif.search(plat)
        if trouve and trouve.group() not in plat_source:
            return nom
    return ''


def _recoudre(gauche: str, droite: str) -> str:
    """Retire la place d'une consigne sans laisser de trou, de virgule orpheline ou de puce vide."""
    gauche, droite = gauche.rstrip(' \t'), droite.lstrip(' \t')
    if not gauche or not droite or gauche[-1] == '\n' or droite[0] == '\n':
        return re.sub(r'(?m)(?:^|(?<=\n))[ \t]*(?:[-•]|\d{1,2}[.)])\s*\Z', '', gauche) + droite
    if droite[0] in '.,':
        if gauche[-1] in '.!?:;,':
            gauche, droite = (gauche[:-1], droite) if gauche[-1] == ',' else (gauche, droite[1:].lstrip(' \t'))
            return gauche + droite if droite[:1] in ('.', ',', '\n', '') else gauche + ' ' + droite
        return gauche + droite
    return gauche + ' ' + droite


def trier(texte: str, source: str, maximum: int = AJOUTS_MAX) -> tuple[str, list, list]:
    """Le texte sans balise, les consignes gardées, et la raison de chaque retrait."""
    ajouts, rejets = [], []
    while m := _AJOUT.search(texte):  # ce qui précède n'a déjà plus de balise
        avant, apres = texte[:m.start()], texte[m.end():]
        consigne = re.sub(r'\s+', ' ', _BALISE.sub('', m[2])).strip()
        attributs = {n.lower(): v for n, v in re.findall(r'(\w+)\s*=\s*"([^"]*)"', m[1])}
        genre = _plat(attributs.get('quoi', '')).strip()
        genre = genre if genre in ANGLES else 'autre'
        if not re.search(r'\w{3}', consigne):
            raison = 'vide'
        elif '⟦' in consigne:  # un contenu exact s'y trouve : il ne peut pas partir avec la consigne
            raison = 'action' if actes(consigne, source) else 'garde'
        elif not (raison := _raison(consigne, attributs.get('ancre', ''), source)):
            raison = ('garde' if dictee_reprise(consigne, source) else 'repete' if _plat(consigne) in _plat(avant)
                      else 'trop' if len(ajouts) >= maximum else '')
        if raison in ('', 'garde'):
            if not raison:
                ajouts.append((genre, consigne))
            texte = avant + consigne + apres
        else:
            rejets.append(f'{genre}:{raison}')
            texte = _recoudre(avant, apres)
    return _BALISE.sub('', texte), ajouts, rejets


def lire(sortie: str, source: str, original: str = '', maximum: int = AJOUTS_MAX) -> Rendu:
    """Lit la réponse du modèle. Sans balise, tout est la demande ; une balise cassée ne perd rien."""
    if '</think' not in original:
        sortie = re.sub(r'(?is)\A.*?</think(?:ing)?>', '', sortie)
    m = re.search(r'<demande>([\s\S]*)</demande>', sortie)
    brut = m[1] if m else re.sub(r'\A[\s\S]*?<demande>', '', sortie, count=1)
    texte, ajouts, rejets = trier(brut, source, maximum)
    demande = nettoyer(texte, original)
    if demande.strip(' .').upper() in ('INTACTE', 'INTACT'):
        return Rendu('', (), True, tuple(rejets))
    return Rendu(demande, tuple(ajouts), False, tuple(rejets))
