#!/usr/bin/env python3
"""Compare a French draft and a proposed rewrite offline. Never print the input.

    python3 -IB scripts/compare.py --example
    python3 -IB scripts/compare.py --json < pair.json

No model, history, account or running Hermes instance. This is a second look,
not a replay of a click or a claim that the proposal is faithful.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 60_000
MAX_BYTES = 1_000_000
MESSAGES = {
    'scope': 'Check the decision and its conditions · Qui décide, et sous quelles conditions ?',
    'actor': 'Check who acts · Vérifie qui doit agir.',
    'permission': 'Check for a new commitment · Vérifie les engagements ajoutés.',
    'coverage': 'A subject may be missing · Un sujet a peut-être disparu.',
    'missing': 'Check removed details · Vérifie les chiffres ou repères qui ont disparu.',
    'added': 'Check new numbers · Vérifie les nombres ajoutés.',
    'constraint': 'Check limits or exclusions · Vérifie les limites et les refus.',
    'context': 'Possible unsupported assumption · Le texte suppose peut-être à tort qu’une information manque.',
    'same': 'No material wording change · Le texte semble inchangé.',
}


def unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError('duplicate key')
    return d


def pair(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError('size')
    data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {'draft', 'rewrite'}:
        raise ValueError('fields')
    for value in data.values():
        if not isinstance(value, str) or not value.strip() or len(value) > LIMIT or '\x00' in value:
            raise ValueError('text')
        value.encode('utf-8')
    return data['draft'], data['rewrite']


def flags(p, x, y):
    # Deliberately use the public module's checks, not a second set of regexes.
    indicators = {
        'same': p.controle.meme_texte(x, y),
        'scope': p.portee.alteration(x, y) or p.contraste.derive(x, y) or p.cadrage.analyser(x).verifier(y),
        'actor': p.gestes.deplaces(y, x),
        'permission': p.controle.engagement_ajoute(y, x),
        'coverage': p.chantiers.groupes_absents(x, y),
        'missing': p.disparus(x, y),
        'added': p.controle.nouveaux_nombres(y, x),
        'constraint': p.limites_perdues(x, y),
        'context': p.contraste.suppose_vide(x, y),
    }
    return [k for k, v in indicators.items() if v]


def offline(event, args):
    if event.startswith(('socket.', 'subprocess.', 'os.system')):
        raise RuntimeError('offline')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--example', action='store_true', help='Use two fictional rewrites of the same draft')
    parser.add_argument('--json', action='store_true', help='Print only status codes, never the input')
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    sys.addaudithook(offline)
    sys.path.insert(0, str(ROOT / 'demo'))
    from demo import load
    plugin = load()
    try:
        if args.example:
            cases = json.loads((ROOT / 'examples' / 'intent.json').read_text(encoding='utf-8'))
            c = next(row for row in cases if row['id'] == 'condition')
            groups = [(key, c['draft'], c[key]) for key in ('keep', 'reject')]
        else:
            if sys.stdin.isatty():
                parser.print_help()
                return 2
            groups = [('pair', *pair(sys.stdin.buffer.read(MAX_BYTES + 1)))]
    except (ValueError, StopIteration, RecursionError):
        print('{"error":"invalid_input"}' if args.json else 'Invalid input · Donne un objet JSON avec deux textes non vides : draft et rewrite.')
        return 2
    try:
        results = {label: flags(plugin, draft, rewrite) for label, draft, rewrite in groups}
    except Exception:
        print('{"error":"check_failed"}' if args.json else 'Check failed · Comparaison impossible.')
        return 2
    if args.json:
        print(json.dumps({'version': plugin.REVISION, 'flags': results}))
    else:
        for label, signals in results.items():
            print(label + ':')
            for k in signals:
                print('  ' + MESSAGES[k])
            if not signals:
                print('  No flags, not proof · Aucun signal détecté. Relis les deux textes.')
    if args.example:
        return 0 if not results['keep'] and 'scope' in results['reject'] else 2
    return 1 if results['pair'] else 0


if __name__ == '__main__':
    sys.exit(main())
