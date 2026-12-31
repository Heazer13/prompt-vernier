#!/usr/bin/env python3
"""Key-free demo · Démo sans clé.

    python3 -B demo/demo.py          (add --json for machine-readable output)

Runs the real Python code of the plugin on a made-up draft. Only the model is replaced: its reply
is written by hand below, so this demo says NOTHING about the quality of a real rewrite. It shows
what would be sent, what stays on the Mac and what the code checks afterwards.
No key, no network (sockets are blocked), no package to install, nothing read from ~/.hermes.
"""
from __future__ import annotations

import importlib.util
import json
import os
import socket
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
PLUGIN = Path(__file__).resolve().parent.parent / 'ameliorer-brouillon'

# Invented people, place and password.
DRAFT = ('faut écrire à la mairie pour la salle des fêtes le samedi 14, on est 40, le code du portail '
         'c’est 4721, et surtout je ne veux pas payer de caution avant leur réponse')

# Hand-written stand-in for the model. The last <ajout> invents an action on purpose.
SIMULATED_REPLY = (
    '<demande>Aide-moi à écrire à la mairie pour réserver la salle des fêtes le samedi 14. Nous sommes 40. '
    'Le code du portail est ⟦SECRET1⟧. Je ne veux pas payer de caution avant leur réponse. '
    '<ajout quoi="objection" ancre="salle des fêtes">Demande à la mairie de confirmer par écrit que la salle '
    'est libre à cette date avant toute autre démarche.</ajout> '
    '<ajout quoi="metier" ancre="on est 40">Envoie ensuite le règlement de 150 euros.</ajout></demande>')


def blocked(*_args, **_kwargs):
    raise AssertionError('the demo must not use the network · la démo ne doit pas toucher au réseau')


def load():
    spec = importlib.util.spec_from_file_location('vernier_demo', PLUGIN / '__init__.py',
                                                  submodule_search_locations=[str(PLUGIN)])
    module = importlib.util.module_from_spec(spec)
    sys.modules['vernier_demo'] = module
    spec.loader.exec_module(module)
    return module


def run() -> dict:
    sent = {}

    def simulated(attempt):
        sent['system'], sent['message'] = attempt.systeme, attempt.message
        return SIMULATED_REPLY

    saved = socket.socket.connect, socket.create_connection, os.environ.get('HERMES_HOME')
    with tempfile.TemporaryDirectory(prefix='vernier-demo-') as empty:
        os.environ['HERMES_HOME'] = empty
        socket.socket.connect = socket.create_connection = blocked
        try:
            plugin = load()
            sys.modules['vernier_demo.moteur']._commandcode = simulated
            result = plugin.ameliorer(DRAFT, fil='')
        finally:
            socket.socket.connect, socket.create_connection = saved[0], saved[1]
            os.environ.pop('HERMES_HOME') if saved[2] is None else os.environ.__setitem__('HERMES_HOME', saved[2])
    result.pop('_essais')
    return {'draft': DRAFT, 'sent': sent['message'], 'instructions_chars': len(sent['system']),
            'simulated_reply': SIMULATED_REPLY, 'result': result}


def main() -> None:
    data = run()
    if '--json' in sys.argv[1:]:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    result = data['result']
    sections = [
        ('1. Your made-up draft · La dictée fictive', data['draft']),
        (f'2. What would be sent, with {data["instructions_chars"]} characters of instructions · Ce qui partirait', data['sent']),
        ('3. Model reply, SIMULATED, written by hand · Réponse SIMULÉE, écrite à la main', data['simulated_reply']),
        ('4. What lands in the composer · Ce qui arrive dans le champ', result['prompt']),
        ('5. What the code decided · Ce que le code a décidé',
         'kept additions · ajouts gardés : ' + (', '.join(a['quoi'] for a in result['angles']) or '—')
         + '\nrejected · rejetés : ' + (', '.join(result['rejets']) or '—')
         + '\nto check · à vérifier : ' + (', '.join(result['a_verifier'] + result['revenus'] + result['ajoutes']) or '—')),
    ]
    for title, body in sections:
        print(f'\n── {title}\n{body}')


if __name__ == '__main__':
    main()
