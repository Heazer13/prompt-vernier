"""The install check, on a throwaway HERMES_HOME. Standard library only, no network.

    python3 -B tests/test_doctor.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ID = 'ameliorer-brouillon'
MARKER = '.hermes-package.json'
CANARY = 'CANARY-private-text'
NO_CACHE = shutil.ignore_patterns('__pycache__', '*.pyc', '.DS_Store')

# Runs doctor.py and lists what it opened inside the box (names opened from a folder handle are relative).
SPY = '''
import argparse, json, os, pathlib, runpy, stat, sys
opened, box, script = [], sys.argv[1], sys.argv[2]
def hook(event, args):
    if (event == 'open' and isinstance(args[0], str) and not args[0].endswith('.pyc')  # Python's own cache
            and (not os.path.isabs(args[0]) or args[0].startswith(box))):
        opened.append(args[0])
sys.argv = [script, '--json']
code = compile(pathlib.Path(script).read_bytes(), script, 'exec')
sys.addaudithook(hook)
try:
    exec(code, {'__name__': '__main__', '__file__': script})
except SystemExit:
    pass
print(json.dumps(opened), file=sys.stderr)
'''


def snapshot(folder: Path) -> dict:
    found = {}
    for path in folder.rglob('*'):
        info = path.lstat()
        content = path.read_bytes() if path.is_file() and not path.is_symlink() else None
        found[path.relative_to(folder).as_posix()] = (info.st_mode, info.st_mtime_ns, content)
    return found


class Doctor(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory(prefix='vernier-doctor-')
        self.addCleanup(self._temporary.cleanup)
        self.box = Path(self._temporary.name).resolve()
        self.hermes = self.box / '.hermes'
        self.hermes.mkdir()
        (self.hermes / '.env').write_text(f'FAKE_KEY={CANARY}\n')
        (self.hermes / 'config.yaml').write_text(f'# {CANARY}\n')
        self.kit = self.box / 'kit'
        shutil.copytree(ROOT / ID, self.kit / ID, ignore=NO_CACHE)
        (self.kit / 'scripts').mkdir()
        shutil.copy(ROOT / 'scripts' / 'doctor.py', self.kit / 'scripts')
        self.module = self.hermes / 'plugins' / ID
        self.mirror = self.hermes / 'desktop-plugins' / ID

    def install(self):
        shutil.copytree(self.kit / ID, self.module)

    def copy_to_app(self, source=None, **extra):
        """What Hermes does on start: copy desktop/ and record where it came from."""
        shutil.copytree(self.module / 'desktop', self.mirror)
        marker = {'package': ID, 'source': str(source or self.module / 'desktop'), 'sourceMtimeMs': 1, **extra}
        (self.mirror / MARKER).write_text(json.dumps(marker))

    def run_doctor(self, *arguments, hermes=None, expect=0):
        environment = {'PATH': os.environ.get('PATH', ''), 'HOME': str(self.box), 'HERMES_HOME': str(hermes or self.hermes)}
        result = subprocess.run([sys.executable, '-B', str(self.kit / 'scripts' / 'doctor.py'), *arguments],
                                env=environment, capture_output=True, text=True, encoding='utf-8', timeout=30)
        self.assertEqual(result.returncode, expect, result.stdout + result.stderr)
        output = result.stdout + result.stderr
        self.assertNotIn(CANARY, output)
        self.assertNotIn(str(self.box), output)
        return output

    def diagnosis(self, expect=1, **options):
        return json.loads(self.run_doctor('--json', expect=expect, **options))

    def issues(self, data, part):
        return {(issue['file'], issue['problem']) for issue in data[part]['issues']}

    def codes(self, data):
        return [advice['code'] for advice in data['advice']]

    # What the visitor sees

    def test_the_file_list_matches_what_the_repository_ships(self):
        namespace = {'__name__': 'doctor', '__file__': str(ROOT / 'scripts' / 'doctor.py')}
        exec(compile((ROOT / 'scripts' / 'doctor.py').read_bytes(), 'doctor.py', 'exec'), namespace)
        shipped = {p.relative_to(self.kit / ID).as_posix() for p in (self.kit / ID).rglob('*') if p.is_file()}
        self.assertEqual(set(namespace['FILES']), shipped)

    def test_before_install_it_says_not_installed_and_how_to_start(self):
        data = self.diagnosis()
        self.assertEqual((data['result'], data['module']['state'], data['mirror']['state'], data['kit']['state']),
                         ('not_installed', 'absent', 'absent', 'ok'))
        self.assertEqual(self.codes(data), ['install'])

    def test_installed_and_copied_to_the_app_is_ok(self):
        self.install()
        self.copy_to_app()
        data = self.diagnosis(expect=0)
        self.assertEqual((data['result'], data['module']['state'], data['mirror']['state']), ('ok', 'ok', 'ok'))
        self.assertEqual(data['not_checked'], ['activation', 'api_key', 'button_working'])
        text = self.run_doctor()
        for sentence in ('complete and in sync', 'complets et synchronisés', 'Not checked', 'Non contrôlé'):
            self.assertIn(sentence, text)

    def test_names_the_missing_and_changed_module_files(self):
        self.install()
        self.copy_to_app()
        (self.module / 'moteur.py').unlink()
        (self.module / 'methode.txt').write_text(CANARY)
        data = self.diagnosis()
        self.assertEqual(data['module']['state'], 'incomplete')
        self.assertEqual(self.issues(data, 'module'), {('moteur.py', 'missing'), ('methode.txt', 'different')})
        self.assertEqual(self.codes(data), ['update'])
        self.assertIn('moteur.py: missing · absent', self.run_doctor(expect=1))

    def test_installed_but_not_yet_copied_to_the_app(self):
        self.install()
        data = self.diagnosis()
        self.assertEqual((data['module']['state'], data['mirror']['state']), ('ok', 'absent'))
        self.assertEqual(self.codes(data), ['reopen_hermes'])

    def test_a_stale_app_copy_is_not_in_sync(self):
        self.install()
        self.copy_to_app()
        (self.mirror / 'plugin.js').write_text('older interface')
        data = self.diagnosis()
        self.assertEqual(data['mirror']['state'], 'out_of_sync')
        self.assertEqual(self.issues(data, 'mirror'), {('plugin.js', 'different')})
        self.assertEqual(self.codes(data), ['reopen_hermes'])

    def test_an_app_copy_without_its_interface_or_marker_is_incomplete(self):
        self.install()
        self.copy_to_app()
        (self.mirror / 'plugin.js').unlink()
        self.assertEqual(self.diagnosis()['mirror']['state'], 'incomplete')
        shutil.copy(self.module / 'desktop' / 'plugin.js', self.mirror)
        for content in (None, 'not json', '[]', '{"package": 3, "source": 4}', '[' * 100000):
            (self.mirror / MARKER).unlink(missing_ok=True)
            if content:
                (self.mirror / MARKER).write_text(content)
            data = self.diagnosis()
            self.assertEqual((data['mirror']['state'], self.codes(data)), ('incomplete', ['reopen_hermes']))

    def test_a_different_hand_copy_must_be_moved_by_the_visitor(self):
        self.mirror.mkdir(parents=True)
        (self.mirror / 'plugin.js').write_text('placed by hand')
        data = self.diagnosis()
        self.assertEqual(data['result'], 'needs_attention')
        self.assertEqual(self.codes(data)[:2], ['move_app_copy', 'install'])
        self.assertEqual((self.mirror / 'plugin.js').read_text(), 'placed by hand')

    def test_an_app_copy_that_follows_another_folder_is_reported_without_naming_it(self):
        self.install()
        self.copy_to_app(source=f'/elsewhere/{CANARY}/desktop', repo=f'https://{CANARY}@example.invalid/x')
        data = self.diagnosis()
        self.assertEqual(self.issues(data, 'mirror'), {(MARKER, 'other_source')})
        self.assertEqual(self.codes(data), ['other_source'])

    # Safety

    def test_links_are_refused_and_never_read(self):
        outside = self.box / CANARY
        outside.mkdir()
        (outside / 'plugin.js').write_text(CANARY)
        cases = (
            ('module', self.module), ('module', self.module / 'moteur.py'),
            ('module', self.module / 'prompt-optimizer'), ('module', self.hermes / 'plugins'),
            ('mirror', self.mirror), ('mirror', self.mirror / 'plugin.js'), ('mirror', self.mirror / MARKER),
            ('mirror', self.hermes / 'desktop-plugins'),
        )
        for section, place in cases:
            with self.subTest(place=place.relative_to(self.hermes).as_posix()):
                for folder in ('plugins', 'desktop-plugins'):
                    if (self.hermes / folder).is_symlink():
                        (self.hermes / folder).unlink()
                    shutil.rmtree(self.hermes / folder, ignore_errors=True)
                self.install()
                self.copy_to_app()
                # The link points at an exact copy: it is refused for being a link, not for differing.
                kept = self.box / 'kept'
                if kept.is_dir():
                    shutil.rmtree(kept)
                elif kept.exists():
                    kept.unlink()
                place.rename(kept)
                place.symlink_to(kept)
                data = self.diagnosis()
                self.assertEqual(data[section]['state'], 'refused')
                self.assertIn('link', {issue['problem'] for issue in data[section]['issues']})

    def test_a_link_in_the_repository_stops_the_check(self):
        (self.kit / ID / 'moteur.py').unlink()
        (self.kit / ID / 'moteur.py').symlink_to(self.hermes / '.env')
        data = self.diagnosis(expect=2)
        self.assertEqual((data['result'], data['module']['state']), ('kit_incomplete', 'unchecked'))
        self.assertEqual(self.issues(data, 'kit'), {('moteur.py', 'link')})

    def test_a_pipe_or_an_oversized_file_cannot_hang_or_fill_memory(self):
        self.install()
        self.copy_to_app()
        (self.module / 'texte.py').unlink()
        os.mkfifo(self.module / 'texte.py')
        with (self.module / 'fusion.py').open('wb') as stream:
            stream.truncate(64 * 1024 * 1024)
        data = self.diagnosis()
        self.assertEqual(self.issues(data, 'module'), {('texte.py', 'unreadable'), ('fusion.py', 'unreadable')})

    def test_opens_only_the_files_it_ships(self):
        self.install()
        self.copy_to_app()
        (self.module / f'{CANARY}.txt').write_text(CANARY)
        (self.hermes / 'sessions').mkdir()
        (self.hermes / 'sessions' / 'chat.json').write_text(CANARY)
        environment = {'PATH': os.environ.get('PATH', ''), 'HOME': str(self.box), 'HERMES_HOME': str(self.hermes)}
        result = subprocess.run([sys.executable, '-B', '-c', SPY, str(self.box), str(self.kit / 'scripts' / 'doctor.py')],
                                env=environment, capture_output=True, text=True, encoding='utf-8', timeout=30)
        self.assertEqual(json.loads(result.stdout)['result'], 'ok', result.stderr)
        shipped = {p.name for p in (self.kit / ID).rglob('*')}
        allowed = shipped | {MARKER, ID, 'plugins', 'desktop-plugins', str(self.hermes), str(self.kit)}
        opened = set(json.loads(result.stderr))
        self.assertIn('moteur.py', opened)  # the spy does see the reads
        self.assertLessEqual(opened, allowed)

    def test_writes_nothing_and_never_runs_the_module(self):
        self.install()
        self.copy_to_app()
        trap = f'open({str(self.box / "ran")!r}, "w").close()\n'
        (self.module / '__init__.py').write_text(trap)
        before = snapshot(self.box)
        self.run_doctor(expect=1)
        self.run_doctor('--json', expect=1)
        self.assertEqual(snapshot(self.box), before)

    def test_the_export_is_the_same_on_another_machine(self):
        self.install()
        (self.module / 'gestes.py').unlink()
        first = self.run_doctor('--json', expect=1)
        other = self.box / 'another-person' / 'custom-hermes'
        shutil.copytree(self.hermes, other)
        self.assertEqual(self.run_doctor('--json', hermes=other, expect=1), first)

    def test_named_profile_or_missing_home_cannot_be_checked(self):
        profile = self.hermes / 'profiles' / CANARY
        profile.mkdir(parents=True)
        self.assertEqual(self.diagnosis(hermes=profile, expect=2)['reason'], 'named_profile')
        data = self.diagnosis(hermes=self.box / CANARY, expect=2)
        self.assertEqual(data['reason'], 'no_hermes_folder')
        self.assertFalse((self.box / CANARY).exists())

    def test_a_typo_is_not_echoed_back(self):
        self.assertIn('Unknown option', self.run_doctor(f'--home=/private/{CANARY}', expect=2))


if __name__ == '__main__':
    unittest.main()
