"""Install and restore on a throwaway HERMES_HOME. Standard library only.

    python3 -B tests/test_install.py
"""
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ID = 'ameliorer-brouillon'


class Cut:
    """Kills the process, without any clean-up, just before its Nth folder or receipt operation.

    An object, not a function: pathlib in Python 3.9 would bind a function as a method.
    """
    left = 0

    def __init__(self, real):
        self.real = real

    def __call__(self, *arguments, **options):
        Cut.left -= 1
        if Cut.left < 0:
            os._exit(9)
        return self.real(*arguments, **options)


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

    @property
    def backups(self):
        return self.hermes / 'backups' / 'prompt-vernier'

    def forked(self, *arguments, cut=None):
        """The same script in a forked process, much quicker to start than a new Python: (exit code, output)."""
        with tempfile.TemporaryFile('w+', encoding='utf-8') as output:
            sys.stdout.flush()
            sys.stderr.flush()
            child = os.fork()
            if not child:
                code = 70
                try:
                    os.dup2(output.fileno(), 1)
                    os.dup2(output.fileno(), 2)
                    sys.stdout, sys.stderr = (open(number, 'w', encoding='utf-8', closefd=False) for number in (1, 2))
                    os.environ.update(HOME=str(self.box), HERMES_HOME=str(self.hermes))
                    sys.argv = [str(self.kit / 'scripts' / 'install.py'), *arguments]
                    if cut is not None:
                        Cut.left = cut
                        for module, name in ((shutil, 'copytree'), (os, 'rename'), (os, 'replace')):
                            setattr(module, name, Cut(getattr(module, name)))
                    runpy.run_path(sys.argv[0], run_name='__main__')
                except SystemExit as end:
                    code = end.code or 0
                finally:
                    sys.stdout.flush()
                    sys.stderr.flush()
                    os._exit(code)
            code = os.waitstatus_to_exitcode(os.waitpid(child, 0)[1])
            output.seek(0)
            return code, output.read()

    def quick(self, *arguments):
        code, output = self.forked(*arguments)
        self.assertEqual(code, 0, output)
        return output

    def cut_script(self, step, *arguments):
        """True if the run was killed before operation number `step`, False if it had fewer operations."""
        code, output = self.forked(*arguments, cut=step)
        self.assertIn(code, (0, 9), output)
        return code == 9

    def older_version(self):
        self.target.mkdir(parents=True)
        (self.target / 'plugin.yaml').write_text('name: older\n')
        (self.target / 'my-note.txt').write_text('mine\n')
        return snapshot(self.target)

    def reset(self, older):
        for folder in (self.target, self.backups):
            shutil.rmtree(folder, ignore_errors=True)
        if older:
            self.older_version()

    def cut_between_the_two_moves(self):
        for step in range(100):
            self.reset(True)
            self.assertTrue(self.cut_script(step, 'install', '--apply'))
            if not self.target.exists():
                return

    def as_1_1_1(self):
        """Receipts written by 1.1.1 hold no fingerprints of the kept folder."""
        for path in self.backups.glob('*/receipt.json'):
            data = json.loads(path.read_text())
            path.write_text(json.dumps({key: data[key] for key in ('installed', 'had_previous', 'restored')}))

    def small_kit(self):
        """The sweeps below run the script hundreds of times: three files are enough."""
        shutil.rmtree(self.kit / ID)
        (self.kit / ID / 'desktop').mkdir(parents=True)
        for name in ('plugin.yaml', '__init__.py', 'desktop/plugin.js'):
            (self.kit / ID / name).write_text('new\n')

    def every_cut(self, action):
        """Every place `action` can be killed, on a first install and on an update, with new and 1.1.1 receipts."""
        self.small_kit()
        for older in (False, True):
            for legacy in (False, True):
                for step in range(100):
                    self.reset(older)
                    before = snapshot(self.target)
                    if action == 'restore':
                        self.quick('install', '--apply')
                    killed = self.cut_script(step, action, '--apply')
                    if legacy:
                        self.as_1_1_1()
                    yield {'action': action, 'older': older, 'legacy': legacy, 'step': step}, before
                    if not killed:
                        break
                self.assertGreater(step, 1)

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

    def test_restore_after_any_cut_gives_the_starting_point_back(self):
        for action in ('install', 'restore'):
            for case, before in self.every_cut(action):
                with self.subTest(**case):
                    self.quick('restore', '--apply')
                    self.assertEqual(snapshot(self.target), before)
                    self.assertIn('Nothing to undo', self.quick('restore', '--apply'))

    def test_install_after_any_cut_needs_no_restore_first_and_one_restore_undoes_it(self):
        for action in ('install', 'restore'):
            for case, before in self.every_cut(action):
                with self.subTest(**case):
                    self.quick('install', '--apply')
                    self.assertEqual(snapshot(self.target), snapshot(self.kit / ID))
                    self.quick('restore', '--apply')
                    self.assertEqual(snapshot(self.target), before)
                    self.assertIn('Nothing to undo', self.quick('restore', '--apply'))

    def test_a_cut_during_the_recovery_is_recovered_too(self):
        for action in ('install', 'restore'):
            for case, before in self.every_cut(action):
                if not case['older'] or case['legacy']:
                    continue
                state = self.box / 'state'
                shutil.copytree(self.hermes, state)
                for recovery in ('install', 'restore'):
                    for second in range(100):
                        shutil.rmtree(self.hermes)
                        shutil.copytree(state, self.hermes)
                        killed = self.cut_script(second, recovery, '--apply')
                        with self.subTest(recovery=recovery, second=second, **case):
                            self.quick('install', '--apply')
                            self.assertEqual(snapshot(self.target), snapshot(self.kit / ID))
                            self.quick('restore', '--apply')
                            self.assertEqual(snapshot(self.target), before)
                        if not killed:
                            break
                shutil.rmtree(state)

    def test_dry_run_after_any_cut_writes_nothing(self):
        for action in ('install', 'restore'):
            for case, _ in self.every_cut(action):
                with self.subTest(**case):
                    state = snapshot(self.hermes)
                    self.quick()
                    self.quick('restore')
                    self.assertEqual(snapshot(self.hermes), state)

    def test_refuses_an_altered_kept_folder(self):
        def edit(kept):
            (kept / 'plugin.yaml').write_text('name: tampered\n')

        def lose(kept):
            (kept / 'my-note.txt').unlink()

        def link(kept):
            (kept / 'link').symlink_to(self.hermes / '.env')

        def swap(kept):
            kept.rename(self.box / f'aside-{len(list(self.box.iterdir()))}')
            kept.symlink_to(self.box)

        for alter in (edit, lose, link, swap):
            with self.subTest(alter.__name__):
                self.reset(True)
                self.run_script('install', '--apply')
                alter(next(self.backups.glob('*/previous')))
                state = snapshot(self.hermes)
                self.run_script('restore', '--apply', expect=1)
                self.assertEqual(snapshot(self.hermes), state)
                self.assertFalse(self.target.is_symlink())

    def test_install_leaves_an_altered_kept_folder_in_the_backups(self):
        self.cut_between_the_two_moves()
        kept = next(self.backups.glob('*/previous'))
        (kept / 'plugin.yaml').write_text('name: tampered\n')
        altered = snapshot(kept)
        self.assertIn(str(kept), self.run_script('install', '--apply'))
        self.assertEqual(snapshot(self.target), snapshot(self.kit / ID))
        self.assertEqual(snapshot(kept), altered)

    def test_a_failed_move_changes_nothing_and_leaves_nothing_pending(self):
        before = self.older_version()
        plugins = self.target.parent
        self.addCleanup(plugins.chmod, 0o755)
        plugins.chmod(0o555)
        self.run_script('install', '--apply', expect=1)
        self.assertEqual(snapshot(self.target), before)
        self.assertIn('Nothing to undo', self.run_script('restore', '--apply'))
        plugins.chmod(0o755)
        self.run_script('install', '--apply')
        plugins.chmod(0o555)
        self.run_script('restore', '--apply', expect=1)
        self.assertEqual(snapshot(self.target), snapshot(self.kit / ID))
        plugins.chmod(0o755)
        self.run_script('restore', '--apply')
        self.assertEqual(snapshot(self.target), before)

    def test_a_missing_kept_folder_is_still_refused(self):
        self.older_version()
        self.run_script('install', '--apply')
        shutil.rmtree(next(self.backups.glob('*/previous')))
        self.assertIn('missing', self.run_script('restore', '--apply', expect=1))
        self.assertEqual(snapshot(self.target), snapshot(self.kit / ID))

    def test_a_folder_placed_by_hand_after_a_cut_is_never_lost(self):
        self.cut_between_the_two_moves()
        kept = next(self.backups.glob('*/previous'))
        (kept.parent / 'removed').mkdir()
        (kept.parent / 'removed' / 'earlier.txt').write_text('earlier\n')
        self.target.mkdir()
        (self.target / 'by-hand.txt').write_text('hand\n')
        shown = self.run_script('restore', '--apply')
        self.assertTrue((self.target / 'my-note.txt').is_file())
        [moved] = self.backups.glob('*/*/by-hand.txt')
        self.assertIn(str(moved.parent), shown)
        self.assertEqual(len(list(self.backups.glob('*/removed/earlier.txt'))), 1)

    def test_order_survives_a_clock_set_back(self):
        self.run_script('install', '--apply')
        first = snapshot(self.target)
        [slot] = self.backups.iterdir()
        slot.rename(self.backups / '20990101-000000-001')
        (self.kit / ID / 'methode.txt').write_text('newer\n')
        self.run_script('install', '--apply')
        self.run_script('restore', '--apply')
        self.assertEqual(snapshot(self.target), first)

    def test_an_unreadable_receipt_is_named_and_does_not_block_an_install(self):
        self.run_script('install', '--apply')
        receipt = next(self.backups.glob('*/receipt.json'))
        for content in ('', '[]', '{}'):
            receipt.write_text(content)
            with self.subTest(content):
                self.assertIn(str(receipt), self.run_script('restore', '--apply', expect=1))
                (self.kit / ID / 'methode.txt').write_text(f'newer {content}\n')
                self.assertIn(str(receipt), self.run_script('install', '--apply'))
                self.assertEqual(snapshot(self.target), snapshot(self.kit / ID))

    def test_only_names_a_folder_that_really_exists(self):
        self.run_script('install', '--apply')
        shutil.rmtree(self.target)
        self.assertNotIn('removed', self.run_script('restore', '--apply'))


if __name__ == '__main__':
    unittest.main()
