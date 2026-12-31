"""Un clic, une génération. DeepSeek par l'abonnement Command Code, et rien d'autre.

Aucun appel en parallèle, aucun autre fournisseur, aucun autre modèle dans ce fichier. Une seconde
tentative ne part que si la première n'a rien donné d'utilisable, jamais plus de deux par clic.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import contextvars
import hashlib
import threading
import time
from pathlib import Path
from typing import NamedTuple

COMMANDCODE = 'https://api.commandcode.ai/provider/v1/chat/completions'
AGENT = 'Prompt-Vernier/10.0'
PLAFOND = 150.0      # garde-fou contre une attente infinie, jamais affiché
JETONS = 24000       # réflexion comprise
TENTATIVES = 2       # par clic, reprise comprise
PAUSE = 1.5          # avant une seconde tentative
_SESSION = contextvars.ContextVar('cc_session',default='')

def choisir_session(session):
    ident = session if isinstance(session, str) and session else secrets.token_hex(18)
    _SESSION.set('pv-' + hashlib.sha256(ident.encode()).hexdigest())
_PASSAGERS = {'charge', 'service', 'reseau', 'vide', 'coupe'}


class Moteur(NamedTuple):
    service: str             # commandcode, le seul connu
    modele: str
    nom: str                 # ce que l'interface affiche
    effort: str = 'high'
    silence: float = 50.0    # secondes sans aucun signe de vie avant d'abandonner la tentative
    patience: float = 140.0  # secondes sans le premier mot du texte


MOTEURS = (Moteur('commandcode', 'deepseek/deepseek-v4.1-flash', 'DeepSeek'),)


class Echec(Exception):
    """code : cle, quota, charge, modele, service, reseau, vide, coupe, long_rendu, absent, annule, delai,
    ou le défaut constaté dans le texte : copie, voix, reponse, perte."""

    def __init__(self, code: str, detail: str = ''):
        super().__init__(code)
        self.code, self.detail = code, detail


def cle_commandcode() -> str:
    cle = os.environ.get('COMMANDCODE_API_KEY', '').strip()
    if not cle:
        try:
            from hermes_constants import get_hermes_home
            maison = Path(get_hermes_home())
        except Exception:
            maison = Path.home() / '.hermes'
        try:
            for ligne in (maison / '.env').read_text(encoding='utf-8').splitlines():
                nom, _, valeur = ligne.partition('=')
                if nom.strip().removeprefix('export ').strip() == 'COMMANDCODE_API_KEY':
                    cle = valeur.strip().strip('"\'')
        except OSError:
            pass
    if not cle:
        raise Echec('cle')
    return cle


def _refus(statut: int, corps: str) -> Echec:
    try:
        message = str((json.loads(corps).get('error') or {}).get('message') or '')
    except (ValueError, AttributeError):
        message = ''
    bas = message.lower()
    if statut == 402 or 'usage limit' in bas or 'insufficient' in bas and 'resource' not in bas:
        reprise = re.search(r'resets? in ([^).,]+)', message)
        return Echec('quota', reprise.group(1).strip()[:40] if reprise else '')
    if statut in (401, 403):
        return Echec('cle')
    if statut == 429:
        return Echec('charge')
    return Echec('modele' if statut in (400, 404, 422) else 'service')


class Essai(threading.Thread):
    """Une tentative. `signe` avance à chaque mot reçu, réflexion comprise ; `ecrit` au premier mot du texte."""

    def __init__(self, moteur: Moteur, systeme: str, message: str, reveil: threading.Condition):
        super().__init__(daemon=True, name='ameliorer-' + moteur.modele)
        self.ident_session = _SESSION.get() or secrets.token_hex(20)
        self.moteur, self.systeme, self.message, self.reveil = moteur, systeme, message, reveil
        self.texte, self.erreur, self.fini, self.stop, self.ecrit = '', None, False, False, False
        self.debut = self.signe = time.monotonic()
        self.ms = 0
        # Attesté par le fournisseur dans sa réponse, jamais supposé.
        self.reflexion, self.jetons, self.servi, self.source = 0, 0, '', ''

    def run(self):
        try:
            if self.moteur.service != 'commandcode':
                raise Echec('absent')
            self.texte = _commandcode(self)
            if self.servi and not self.servi.lower().removeprefix('deepseek/').startswith('deepseek-v4.1-flash'):
                raise Echec('modele')
            if not self.texte.strip():
                raise Echec('vide')
        except Echec as e:
            self.erreur = e
        except Exception as e:  # jamais le texte de l'exception : il pourrait citer la dictée
            nom = type(e).__name__
            self.erreur = Echec('reseau' if 'Connect' in nom else 'delai' if 'Timeout' in nom else 'service', nom)
        finally:
            self.ms = round((time.monotonic() - self.debut) * 1000)
            self.fini = True
            with self.reveil:
                self.reveil.notify_all()

    def muet(self) -> bool:
        maintenant = time.monotonic()
        return (maintenant - self.signe > self.moteur.silence
                or not self.ecrit and maintenant - self.debut > self.moteur.patience)


def _commandcode(essai: Essai) -> str:
    import httpx
    # Ni outil ni fonction dans la demande : le modèle ne peut rien lancer, seulement rendre un texte.
    corps = {'model': essai.moteur.modele, 'reasoning_effort': essai.moteur.effort, 'max_tokens': JETONS,
             'stream': True, 'stream_options': {'include_usage': True},
             'messages': [{'role': 'system', 'content': essai.systeme}, {'role': 'user', 'content': essai.message}]}
    entetes = {'Authorization': 'Bearer ' + cle_commandcode(), 'User-Agent': AGENT, 'CommandCode-Session-Id': essai.ident_session}
    morceaux, fin = [], None
    essai.signal_reflexion = False
    with httpx.Client(timeout=httpx.Timeout(60, connect=10), trust_env=False) as client:
        with client.stream('POST', COMMANDCODE, headers=entetes, json=corps) as flux:
            if flux.status_code != 200:
                raise _refus(flux.status_code, flux.read().decode('utf-8', 'replace')[:4000])
            for ligne in flux.iter_lines():
                if essai.stop:
                    raise Echec('annule')
                if not ligne.startswith('data:'):
                    continue
                donnee = ligne[5:].strip()
                if donnee == '[DONE]':
                    break
                paquet = json.loads(donnee)
                if paquet.get('error'):
                    erreur = paquet['error']
                    statut = erreur.get('status') if isinstance(erreur, dict) else None
                    raise _refus(statut if isinstance(statut, int) else 500, donnee)
                usage = paquet.get('usage') or {}
                essai.reflexion = (usage.get('completion_tokens_details') or {}).get('reasoning_tokens') or essai.reflexion
                essai.jetons = usage.get('total_tokens') or essai.jetons
                essai.source = str((usage.get('commandcode') or {}).get('billing_source') or essai.source)[:20]
                essai.servi = str(paquet.get('model') or essai.servi)[:60]
                for choix in paquet.get('choices') or []:
                    delta = choix.get('delta') or {}
                    if delta.get('reasoning_content') or delta.get('reasoning'):
                        essai.signal_reflexion = True
                    if delta.get('content') or delta.get('reasoning_content') or delta.get('reasoning'):
                        essai.signe = time.monotonic()
                    if delta.get('content'):
                        essai.ecrit = True
                        morceaux.append(delta['content'])
                    fin = choix.get('finish_reason') or fin
    if fin == 'length':
        raise Echec('long_rendu')
    if fin != 'stop':  # filtré ou interrompu : jamais rendu comme bon
        raise Echec('coupe' if morceaux else 'vide')
    return ''.join(morceaux)


def produire(systeme: str, message: str, annule: threading.Event | None = None, moteurs=None, etape=None,
             essais: list | None = None, limite: float | None = None) -> Essai:
    """L'essai réussi. `essais` reçoit chaque tentative, y compris en cas d'échec."""
    file = list(MOTEURS if moteurs is None else moteurs)
    essais = [] if essais is None else essais
    limite = time.monotonic() + PLAFOND if limite is None else limite
    if not file:
        raise Echec('absent')
    while True:
        essai = _suivre(file[0], systeme, message, annule, etape, essais, limite)
        if not essai.erreur:
            return essai
        code = essai.erreur.code
        if len(file) > 1 and code not in ('quota', 'cle', 'delai'):
            file.pop(0)          # une liste fournie par l'appelant se suit dans l'ordre, l'une après l'autre
        elif code not in _PASSAGERS or len(essais) >= TENTATIVES or time.monotonic() + PAUSE > limite:
            raise essai.erreur
        elif annule is not None and annule.wait(PAUSE):
            raise Echec('annule')
        elif annule is None:
            time.sleep(PAUSE)


def _suivre(moteur, systeme, message, annule, etape, essais, limite) -> Essai:
    reveil, dit = threading.Condition(), None
    essai = Essai(moteur, systeme, message, reveil)
    reprise = bool(essais)
    essais.append(essai)
    essai.start()
    try:
        while not essai.fini:
            if annule is not None and annule.is_set():
                raise Echec('annule')
            if essai.muet() or time.monotonic() > limite:
                raise Echec('delai')
            etat = 'ecrit' if essai.ecrit else 'reprend' if reprise else 'reflechit'
            if etape and etat != dit:
                dit = etat
                etape(moteur.nom, etat)
            with reveil:
                if not essai.fini:
                    reveil.wait(0.2)
        return essai
    except Echec as e:
        essai.erreur = e
        raise
    finally:
        essai.stop = True
