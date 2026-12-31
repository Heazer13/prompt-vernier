"""Offline minimal pairs. The French texts are fictional test fixtures, not model outputs."""
from pathlib import Path
import json
import os
import socket
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'demo'))
from demo import blocked, load


def classify(plugin, case, proposal):
    if case['check'] == 'agency':
        return bool(plugin.portee.alteration(case['draft'], proposal))
    if case['check'] == 'coverage':
        return bool(plugin.chantiers.groupes_absents(case['draft'], proposal))
    frame = plugin.cadrage.analyser(case['draft'])
    expected = {'priority': 'priorite', 'batch': 'procede'}[case['check']]
    if frame.mode != expected:
        raise ValueError(f"{case['id']}: detector not reached")
    return bool(frame.verifier(proposal))


def main():
    data = json.loads((ROOT / 'examples' / 'intent.json').read_text(encoding='utf-8'))
    if not data or len({c['id'] for c in data}) != len(data):
        raise ValueError('Use distinct case ids')
    # CLI-only: the process ends with the temporary profile. No RPC, LLM or network.
    socket.socket.connect = socket.create_connection = blocked
    with tempfile.TemporaryDirectory(prefix='vernier-pairs-') as name:
        os.environ['HERMES_HOME'] = name
        plugin = load()
        for case in data:
            print('\n' + case['id'] + ' — ' + case['draft'])
            for field, expected in [('keep', False), ('reject', True)]:
                flag = classify(plugin, case, case[field])
                print(('  ⚠' if flag else '  ✓'), case[field])
                if flag != expected:
                    raise SystemExit(f"Unexpected result: {case['id']} / {field}")
    print(f"\nOK: {len(data)} pairs · {len(data)*2} checks · no model · no network")


if __name__ == '__main__':
    main()
