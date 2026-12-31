"""Local comparison CLI: real exit codes, synthetic strings, no user profile."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASE = next(c for c in json.loads((ROOT / 'examples' / 'intent.json').read_bytes()) if c['id'] == 'condition')


class Compare(unittest.TestCase):
    def run_cli(self, value=None, *args, expected=0):
        data = value if isinstance(value, bytes) else json.dumps(value).encode()
        with tempfile.TemporaryDirectory() as home:
            proc = subprocess.run([sys.executable, '-IB', str(ROOT / 'scripts' / 'compare.py'), '--json', *args],
                                  cwd=home, input=data, capture_output=True, timeout=15,
                                  env={'HERMES_HOME': home, 'HOME': home, 'TMPDIR': home})
            self.assertEqual(list(Path(home).iterdir()), [])
        self.assertEqual(proc.returncode, expected, proc.stderr[-250:])
        self.assertEqual(proc.stderr, b'')
        self.assertNotIn(b'NEVER_ECHO', proc.stdout)
        return json.loads(proc.stdout)

    def test_examples(self):
        flags = self.run_cli(None, '--example')['flags']
        self.assertEqual(flags['keep'], [])
        self.assertIn('scope', flags['reject'])

    def test_standard_input(self):
        for field in ('keep', 'reject'):
            r = self.run_cli({'draft': CASE['draft'], 'rewrite': CASE[field]}, expected=int(field == 'reject'))
            self.assertEqual(bool(r['flags']['pair']), field == 'reject')

    def test_non_echo_and_changed_value(self):
        flags = self.run_cli({'draft': 'Pour NEVER_ECHO, limite le coût à 48 euros.',
                              'rewrite': 'Pour NEVER_ECHO, limite le coût à 84 euros.'}, expected=1)['flags']['pair']
        self.assertIn('missing', flags)
        self.assertIn('added', flags)

    def test_unchanged(self):
        self.assertIn('same', self.run_cli({'draft': 'NEVER_ECHO', 'rewrite': 'NEVER_ECHO'}, expected=1)['flags']['pair'])

    def test_invalid_input_is_not_a_pass(self):
        for value in (b'{NEVER_ECHO', b'\xff', {}, {'draft': 'a', 'rewrite': ' '},
                      {'draft': 'a', 'rewrite': 3}, {'draft': 'a', 'rewrite': 'y' * 60001},
                      b'{"draft":"a","rewrite":"b","draft":"NEVER_ECHO"}'):
            self.assertEqual(self.run_cli(value, expected=2), {'error': 'invalid_input'})


if __name__ == '__main__':
    unittest.main()
