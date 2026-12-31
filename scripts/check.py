#!/usr/bin/env python3
"""Run the repository checks locally · Lancer les contrôles du dépôt sur sa machine.

    python3 -B scripts/check.py          syntax, unit tests, offline demos
    python3 -B scripts/check.py --ui     also the interface bench (headless Chrome, fake host)

The launcher uses the standard library only; the checks do not. The service tests need Python 3.9+
with httpx (the Python shipped with Hermes Desktop has it). --ui needs Node 18+, Chrome and the
packages listed in CONTRIBUTING. Nothing is installed or downloaded by the launcher.

    --python PATH      interpreter for the checks (default: this one, else the Hermes Desktop one)
    MODULES, CHROME    with --ui: node_modules folder (default ./node_modules) and browser binary

Each script runs with a temporary HOME and HERMES_HOME and a fresh environment without your
variables. This is environment isolation, not a system sandbox.
Exit code: 0 all passed, 1 a check failed, 2 a prerequisite is missing (nothing was run).
"""
from __future__ import annotations

import argparse
import ast
import os
import plistlib
import shutil
import signal
import subprocess
import sys
import tempfile
import tokenize
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_PYTHON = Path('/Applications/Hermes Agent.app/Contents/Resources/agent-payload/venv/bin/python')
TIMEOUT = 900  # seconds, per script

REQUIRED = ('tests/test_install.py', 'tests/test_service.py', 'demo/demo.py', 'demo/intent.py')
OPTIONAL = ('tests/test_doctor.py', 'tests/test_check.py', 'tests/test_compare.py')  # run when present
UI_FILES = ('tests/barre.test.mjs', 'tests/barre.banc.js')
UI_PACKAGES = ('esbuild', 'playwright-core', 'react', 'react-dom', 'nanostores', '@nanostores/react')

NODE_PROBE = """
const load = require('node:module').createRequire(require('node:path').join(process.argv[1], 'x.js'))
const missing = process.argv.slice(2).filter(name => { try { load.resolve(name); return false } catch { return true } })
if (missing.length) { console.log('missing packages · paquets absents : ' + missing.join(', ')); process.exit(1) }
try { load('esbuild').transformSync('') } catch (e) { console.log('esbuild does not run · ne démarre pas : ' + e.message.split('\\n')[0]); process.exit(1) }
const version = name => { try { return load(name + '/package.json').version } catch { return '?' } }
console.log(process.argv.slice(2).map(name => name + ' ' + version(name)).join(', '))
"""


def say(line: str = '') -> None:
    print(line, flush=True)


def isolated_env(box: Path) -> dict[str, str]:
    """A new environment: nothing of the caller's is kept except PATH."""
    home, temporary = box / 'home', box / 'tmp'
    (home / '.hermes').mkdir(parents=True, exist_ok=True)
    temporary.mkdir(exist_ok=True)
    env = {
        'PATH': os.environ.get('PATH', os.defpath),
        'HOME': str(home), 'USERPROFILE': str(home), 'HERMES_HOME': str(home / '.hermes'),
        'TMPDIR': str(temporary), 'TMP': str(temporary), 'TEMP': str(temporary),
        'LANG': 'en_US.UTF-8', 'PYTHONIOENCODING': 'utf-8',
        'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONNOUSERSITE': '1',
    }
    if 'SYSTEMROOT' in os.environ:  # Windows cannot start a process without it
        env['SYSTEMROOT'] = os.environ['SYSTEMROOT']
    return env


def capture(command: list[str], env: dict[str, str]) -> tuple[bool, str]:
    try:
        result = subprocess.run(command, env=env, cwd=env['TMPDIR'], capture_output=True,
                                encoding='utf-8', errors='replace', timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, str(error)
    return result.returncode == 0, (result.stdout.strip() or result.stderr.strip())


def probe_python(path: str, env: dict[str, str]) -> str | None:
    """Versions when this interpreter can run the checks, else None."""
    code = ('import sys\nassert sys.version_info >= (3, 9)\nimport httpx\n'
            'print("Python %s, httpx %s" % (sys.version.split()[0], httpx.__version__))')
    passed, output = capture([path, '-B', '-c', code], env)
    return output if passed else None


def app_version(python: str) -> str:
    """Version of the macOS app that ships this interpreter, if any."""
    for parent in Path(python).parents:
        if parent.suffix == '.app':
            try:
                with (parent / 'Contents' / 'Info.plist').open('rb') as stream:
                    return f', {parent.stem} {plistlib.load(stream)["CFBundleShortVersionString"]}'
            except (OSError, ValueError, KeyError):
                break
    return ''


def find_python(chosen: str | None, env: dict[str, str]) -> tuple[str, str] | None:
    if chosen:  # an explicit choice is never replaced
        candidates = [os.path.abspath(shutil.which(chosen) or chosen)]
    else:
        candidates = [sys.executable] + ([str(APP_PYTHON)] if APP_PYTHON.is_file() else [])
    for path in candidates:
        versions = probe_python(path, env)
        if versions:
            return path, versions + app_version(path)
    return None


def ui_prerequisites(env: dict[str, str]) -> tuple[dict[str, str], list[str], str]:
    """(variables for the bench, problems, versions). Starts no browser."""
    problems = [f'{name} missing · absent' for name in UI_FILES if not (ROOT / name).is_file()]
    modules = Path(os.environ.get('MODULES') or ROOT / 'node_modules').resolve()
    versions = ''
    node = shutil.which('node', path=env['PATH'])
    if not node:
        problems.append('node not found in PATH · node introuvable')
    else:
        passed, number = capture([node, '-p', 'process.versions.node'], env)
        if not passed or int(number.split('.')[0]) < 18:
            problems.append(f'Node 18+ required · requis (found · trouvé : {number})')
        else:
            passed, output = capture([node, '-e', NODE_PROBE, '--', str(modules), *UI_PACKAGES], env)
            if passed:
                versions = f'Node {number}, {output}'
            else:
                problems.append(f'{output}\n    MODULES = {modules}')
    default = {'darwin': '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
               'linux': '/opt/google/chrome/chrome'}.get(sys.platform, '')
    chosen = os.environ.get('CHROME')
    chrome = os.path.abspath(chosen) if chosen else default
    if not (chrome and os.path.isfile(chrome) and os.access(chrome, os.X_OK)):
        problems.append('no browser: install Google Chrome or set CHROME to a Chromium binary · '
                        'pas de navigateur : installe Chrome ou indique CHROME')
    variables = {'MODULES': str(modules)}
    if chosen:
        variables['CHROME'] = chrome
    return variables, problems, versions


def check_syntax() -> bool:
    """Parse every Python file of the repository for Python 3.9, without writing bytecode."""
    count, errors = 0, []
    for folder, names, files in os.walk(ROOT):
        names[:] = sorted(n for n in names if not n.startswith('.') and n not in ('node_modules', '__pycache__')
                          and not os.path.isfile(os.path.join(folder, n, 'pyvenv.cfg')))
        for name in sorted(f for f in files if f.endswith('.py') and not f.startswith('.')):
            path = Path(folder) / name
            count += 1
            try:
                with tokenize.open(path) as stream:
                    source = stream.read()
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    ast.parse(source, str(path), feature_version=(3, 9))
                    compile(source, str(path), 'exec', dont_inherit=True)
            except (SyntaxError, ValueError, OSError) as error:
                errors.append(f'  {path.relative_to(ROOT).as_posix()}:{getattr(error, "lineno", "?")}: {error}')
    say('\n'.join([f'{count} Python files · fichiers Python'] + errors))
    return count > 0 and not errors


def run_script(command: list[str], env: dict[str, str]) -> bool:
    """Run one script, output shown as it comes. Its process group does not outlive the launcher."""
    process = subprocess.Popen(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                               start_new_session=os.name == 'posix')
    try:
        return process.wait(timeout=TIMEOUT) == 0
    except subprocess.TimeoutExpired:
        say(f'Stopped after · Arrêté après {TIMEOUT} s')
        return False
    finally:
        if process.poll() is None:
            if os.name == 'posix':
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
            process.wait()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--ui', action='store_true', help='also run the interface bench · banc d\'interface')
    parser.add_argument('--python', metavar='PATH', help='interpreter for the checks · interpréteur')
    arguments = parser.parse_args(argv)

    with tempfile.TemporaryDirectory(prefix='vernier-check-') as name:
        env = isolated_env(Path(name).resolve())
        problems = [f'{script} missing · absent' for script in REQUIRED if not (ROOT / script).is_file()]
        found = find_python(arguments.python, env)
        if not found:
            problems.append('need Python 3.9+ with httpx: use the Python of Hermes Desktop, see --python · '
                            'il faut Python 3.9+ avec httpx : celui de Hermès, voir --python')
        ui_variables, ui_versions = {}, ''
        if arguments.ui:
            ui_variables, ui_problems, ui_versions = ui_prerequisites(env)
            problems += ui_problems
        if problems:
            say('Missing prerequisites, nothing was run · Prérequis absents, rien n\'a été lancé :')
            for problem in problems:
                say(f'  - {problem}')
            return 2

        python, versions = found
        say(f'Checks run with · Contrôles lancés avec : {versions}\n  {python}')
        if ui_versions:
            say(f'  {ui_versions}')

        say('\n── Python 3.9 syntax · syntaxe')
        results = [('Python 3.9 syntax · syntaxe', check_syntax())]
        scripts = [*REQUIRED, *(s for s in OPTIONAL if (ROOT / s).is_file())]
        for number, script in enumerate(scripts + (['tests/barre.test.mjs'] if arguments.ui else [])):
            say(f'\n── {script}')
            box = Path(name).resolve() / f'step-{number}'
            step = isolated_env(box)
            if script.endswith('.mjs'):
                step.update(ui_variables)
                command = [shutil.which('node', path=step['PATH']), script]
            else:
                command = [python, '-B', str(ROOT / script)]
            results.append((script, run_script(command, step)))

    say('\n── Summary · Bilan')
    for label, passed in results:
        say(f'  {"ok " if passed else "KO "} {label}')
    for script in OPTIONAL:
        if not (ROOT / script).is_file():
            say(f'  --  {script} (absent)')
    if not arguments.ui:
        say('  --  interface bench not run · banc d\'interface non lancé (--ui)')
    else:
        say('  Interface bench: fake host and fake SDK, not Hermes Desktop · fausse appli et faux SDK.')
    failed = sum(not passed for _label, passed in results)
    say(f'FAILED · ÉCHEC ({failed})' if failed else 'All checks run have passed · Tous les contrôles lancés passent.')
    return 1 if failed else 0


def _terminate(number: int, _frame) -> None:
    sys.exit(128 + number)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _terminate)
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
