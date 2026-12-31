"""The launcher, run on a throwaway fake repository. Standard library only.

    python3 -B tests/test_check.py

The real repository is never checked from here, so the launcher cannot call itself.
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
_SPEC = importlib.util.spec_from_file_location('vernier_check', Path(__file__).resolve().parent.parent / 'scripts' / 'check.py')
check = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check)

# Each fake script records that it ran, and what it could see.
STUB = """import json, os, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
with open(root.parent / 'ran.jsonl', 'a') as log:
    log.write(json.dumps({'script': Path(__file__).name, 'env': dict(os.environ)}) + '\\n')
"""
NODE = shutil.which('node')


class Launcher(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='vernier-check-test-')
        self.addCleanup(temporary.cleanup)
        self.box = Path(temporary.name).resolve()
        self.repo = self.box / 'repo with space'  # an unpacked archive: no .git
        for script in check.REQUIRED:
            self.write(script, STUB)
        self.log = self.box / 'ran.jsonl'
        for target, value in (('ROOT', self.repo), ('probe_python', lambda *_: 'Python test, httpx test')):
            patcher = patch.object(check, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def launch(self, *arguments, expect=0):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = check.main(list(arguments))
        self.assertEqual(code, expect, output.getvalue())
        return output.getvalue()

    def ran(self):
        lines = self.log.read_text().splitlines() if self.log.exists() else []
        return [json.loads(line) for line in lines]

    def test_runs_the_required_scripts_and_writes_nothing_in_the_repository(self):
        before = sorted(p.as_posix() for p in self.repo.rglob('*'))
        text = self.launch()
        self.assertEqual([r['script'] for r in self.ran()], ['test_install.py', 'test_service.py', 'demo.py', 'intent.py'])
        self.assertIn('tests/test_doctor.py (absent)', text)
        self.assertEqual(sorted(p.as_posix() for p in self.repo.rglob('*')), before)

    def test_picks_up_the_doctor_tests_when_present(self):
        self.write('tests/test_doctor.py', STUB)
        self.launch()
        self.assertIn('test_doctor.py', [r['script'] for r in self.ran()])

    def test_hides_the_caller_environment(self):
        private = {'COMMANDCODE_API_KEY': 'made-up', 'HERMES_HOME': str(self.box / 'real'),
                   'PYTHONPATH': str(self.box), 'AMELIORER_SOUS_TEST': str(self.box)}
        with patch.dict(os.environ, private):
            self.launch()
        seen = self.ran()
        for record in seen:
            env = record['env']
            for name in ('COMMANDCODE_API_KEY', 'PYTHONPATH', 'AMELIORER_SOUS_TEST'):
                self.assertNotIn(name, env)
            self.assertNotEqual(env['HERMES_HOME'], private['HERMES_HOME'])
            self.assertNotEqual(env['HOME'], os.environ.get('HOME'))
            self.assertFalse(Path(env['HOME']).exists(), 'temporary home left behind')
        self.assertEqual(len({r['env']['HOME'] for r in seen}), len(seen), 'scripts share a home')

    def test_a_failure_is_reported_and_the_rest_still_runs(self):
        self.write('tests/test_install.py', 'raise SystemExit(1)\n')
        text = self.launch(expect=1)
        self.assertIn('KO  tests/test_install.py', text)
        self.assertEqual(len(self.ran()), 3)

    def test_syntax_errors_fail_even_in_files_no_test_imports(self):
        for source in ('def broken(:\n', 'return 1\n', 'match 1:\n    case 1:\n        pass\n'):
            with self.subTest(source=source):
                self.write('ameliorer-brouillon/unused.py', source)
                text = self.launch(expect=1)
                self.assertIn('ameliorer-brouillon/unused.py', text)

    def test_a_missing_historical_test_is_not_skipped(self):
        (self.repo / 'tests/test_service.py').unlink()
        self.assertIn('tests/test_service.py', self.launch(expect=2))
        self.assertEqual(self.ran(), [])

    def test_a_hanging_script_is_stopped(self):
        self.write('tests/test_install.py', 'import time\ntime.sleep(60)\n')
        with patch.object(check, 'TIMEOUT', 2):
            self.assertIn('KO  tests/test_install.py', self.launch(expect=1))

    def test_no_usable_python_runs_nothing(self):
        with patch.object(check, 'probe_python', lambda *_: None):
            self.assertIn('httpx', self.launch(expect=2))
        self.assertEqual(self.ran(), [])

    def test_an_explicit_python_is_not_replaced(self):
        tried = []
        with patch.object(check, 'probe_python', lambda path, _env: tried.append(path)):
            self.launch('--python', str(self.box / 'absent-python'), expect=2)
        self.assertEqual(tried, [str(self.box / 'absent-python')])

    def bench(self, packages):
        """Fake bench and fake node_modules: the real prerequisite probe, no browser."""
        self.write('tests/barre.banc.js', '')
        self.write('tests/barre.test.mjs', "import { writeFileSync } from 'node:fs'\n"
                   "writeFileSync(new URL('../../ui.json', import.meta.url), JSON.stringify(process.env))\n")
        modules = self.box / 'deps with space' / 'node_modules'  # the name Node looks for
        modules.mkdir(parents=True)
        for name in packages:
            folder = modules / name
            folder.mkdir(parents=True)
            (folder / 'package.json').write_text('{"version": "0.0.0", "main": "index.js"}')
            (folder / 'index.js').write_text('exports.transformSync = () => ({})\n')
        return {'MODULES': str(modules), 'CHROME': sys.executable}  # never launched by the fake bench

    def test_ui_without_packages_fails_before_anything_runs(self):
        with patch.dict(os.environ, self.bench(())):
            text = self.launch('--ui', expect=2)
        self.assertEqual(self.ran(), [])
        self.assertFalse((self.box / 'ui.json').exists())
        self.assertIn('@nanostores/react' if NODE else 'node not found', text)

    def test_ui_without_browser_or_node_fails(self):
        variables = self.bench(check.UI_PACKAGES)
        with patch.dict(os.environ, {**variables, 'CHROME': str(self.box / 'absent'), 'PATH': str(self.box)}):
            text = self.launch('--ui', expect=2)
        self.assertIn('node not found', text)
        self.assertIn('no browser', text)
        self.assertEqual(self.ran(), [])

    def test_ui_without_the_bench_files_fails(self):
        with patch.dict(os.environ, {'CHROME': sys.executable}):
            self.assertIn('tests/barre.test.mjs', self.launch('--ui', expect=2))

    @unittest.skipUnless(NODE, 'node absent')
    def test_ui_runs_the_bench_with_only_its_two_variables(self):
        variables = self.bench(check.UI_PACKAGES)
        with patch.dict(os.environ, {**variables, 'PLUGIN': str(self.box / 'another-copy.js')}):
            self.launch('--ui')
        seen = json.loads((self.box / 'ui.json').read_text())
        self.assertEqual((seen['MODULES'], seen['CHROME']), (variables['MODULES'], variables['CHROME']))
        self.assertNotIn('PLUGIN', seen)


if __name__ == '__main__':
    unittest.main()
