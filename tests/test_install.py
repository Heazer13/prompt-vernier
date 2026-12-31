"""Install and restore on a throwaway HERMES_HOME. Standard library only.

    python3 -B tests/test_install.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ID = 'ameliorer-brouillon'


def snapshot(folder: Path) -> dict:
    if not folder.is_dir():
        return {}
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*') if p.is_file()}


class Install(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory(prefix='vernier-install-')
        self.addCleanup(self._temporary.cleanup)
        self.box = Path(self._temporary.name).resolve()
        self.hermes = self.box / '.hermes'
        self.hermes.mkdir()
        (self.hermes / '.env').write_text('FAKE_KEY=not-a-real-key\n')
        (self.hermes / 'config.yaml').write_text('plugins: {}\n')
        self.target = self.hermes / 'plugins' / ID
        # A throwaway copy of the kit, so a test can change the "new version" freely.
        self.kit = self.box / 'kit'
        shutil.copytree(ROOT / ID, self.kit / ID, ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copytree(ROOT / 'scripts', self.kit / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))

    def run_script(self, *arguments, hermes=None, expect=0):
        environment = {'PATH': os.environ.get('PATH', ''), 'HOME': str(self.box), 'HERMES_HOME': str(hermes or self.hermes)}
        result = subprocess.run([sys.executable, '-B', str(self.kit / 'scripts' / 'install.py'), *arguments],
                                env=environment, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, expect, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_dry_run_writes_nothing(self):
        before = snapshot(self.box)
        self.run_script()
        self.run_script('restore')
        self.assertEqual(snapshot(self.box), before)

    def test_fresh_install_then_restore(self):
        untouched = {name: (self.hermes / name).read_bytes() for name in ('.env', 'config.yaml')}
        self.run_script('install', '--apply')
        self.assertEqual(snapshot(self.target), snapshot(self.kit / ID))
        self.run_script('restore', '--apply')
        self.assertFalse(self.target.exists())
        for name, content in untouched.items():
            self.assertEqual((self.hermes / name).read_bytes(), content)

    def test_update_then_restore_gives_the_previous_folder_back(self):
        self.target.mkdir(parents=True)
        (self.target / 'plugin.yaml').write_text('name: older\n')
        (self.target / 'my-note.txt').write_text('mine\n')
        older = snapshot(self.target)
        self.run_script('install', '--apply')
        self.assertFalse((self.target / 'my-note.txt').exists())
        self.run_script('restore', '--apply')
        self.assertEqual(snapshot(self.target), older)

    def test_second_install_is_a_no_op_and_two_updates_unwind_in_order(self):
        self.run_script('install', '--apply')
        first = snapshot(self.target)
        self.assertIn('identical', self.run_script('install', '--apply'))
        self.assertEqual(len(list((self.hermes / 'backups' / 'prompt-vernier').iterdir())), 1)
        (self.kit / ID / 'methode.txt').write_text('newer\n')
        self.run_script('install', '--apply')
        self.run_script('restore', '--apply')
        self.assertEqual(snapshot(self.target), first)
        self.run_script('restore', '--apply')
        self.assertFalse(self.target.exists())
        self.assertIn('Nothing to undo', self.run_script('restore', '--apply'))

    def test_later_edits_are_kept_on_restore(self):
        self.run_script('install', '--apply')
        (self.target / 'created-later.txt').write_text('keep me\n')
        self.assertIn('modified', self.run_script('restore', '--apply'))
        kept = list((self.hermes / 'backups' / 'prompt-vernier').glob('*/removed/created-later.txt'))
        self.assertEqual([p.read_text() for p in kept], ['keep me\n'])

    def test_nothing_is_left_next_to_the_plugin(self):
        self.target.mkdir(parents=True)
        (self.target / 'plugin.yaml').write_text('name: older\n')
        self.run_script('install', '--apply')
        self.assertEqual([p.name for p in (self.hermes / 'plugins').iterdir()], [ID])

    def test_refuses_a_linked_target(self):
        elsewhere = self.box / 'checkout'
        elsewhere.mkdir()
        (self.hermes / 'plugins').mkdir()
        self.target.symlink_to(elsewhere)
        self.run_script('install', '--apply', expect=1)
        self.assertTrue(self.target.is_symlink())
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_refuses_a_link_inside_the_source(self):
        (self.kit / ID / 'link').symlink_to(self.hermes / '.env')
        self.run_script('install', '--apply', expect=1)
        self.assertFalse(self.target.exists())

    def test_refuses_a_named_profile_and_a_missing_home(self):
        profile = self.hermes / 'profiles' / 'other'
        profile.mkdir(parents=True)
        self.run_script('install', '--apply', hermes=profile, expect=1)
        self.run_script('install', '--apply', hermes=self.box / 'absent', expect=1)
        self.assertFalse((self.box / 'absent').exists())
        self.assertFalse((profile / 'plugins').exists())

    def test_warns_about_an_interface_copied_by_hand(self):
        copy = self.hermes / 'desktop-plugins' / ID
        copy.mkdir(parents=True)
        (copy / 'plugin.js').write_text('old')
        self.assertIn('placed by hand', self.run_script())
        self.assertEqual((copy / 'plugin.js').read_text(), 'old')


if __name__ == '__main__':
    unittest.main()
