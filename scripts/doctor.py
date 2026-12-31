#!/usr/bin/env python3
"""Check a Prompt Vernier install, writing nothing · Vérifier une installation de Prompt Vernier, sans rien écrire.

    python3 -B scripts/doctor.py          readable report, in English and French
    python3 -B scripts/doctor.py --json   the same result, safe to paste in an issue

Standard library only. No network, no key. Compares a fixed list of the module's own files in this
repository with the installed module (HERMES_HOME/plugins) and with the copy the app loads
(HERMES_HOME/desktop-plugins). Never imports the module, follows no link below those folders, and
never opens .env, config.yaml, conversations, logs or memory. It cannot tell whether the module is
enabled, whether a key exists or whether the button works.

Exit: 0 files complete and in sync · 1 something to do · 2 could not check.
"""
from __future__ import annotations

import argparse
import json
import os
import stat
import sys
from pathlib import Path

ID = 'ameliorer-brouillon'
MARKER = '.hermes-package.json'
INTERFACE = 'desktop/plugin.js'
# Every file the module ships. Only these names are ever opened or printed; tests/test_doctor.py
# fails when this list and the repository drift apart.
FILES = (
    'plugin.yaml', '__init__.py', INTERFACE,
    'cadrage.py', 'chantiers.py', 'chantiers.txt', 'contraste.py', 'controle.py', 'fusion.py',
    'gestes.py', 'memoire.py', 'methode.txt', 'moteur.py', 'optimizer.py', 'portee.py', 'texte.py',
    'densite.py', 'routage.py', 'strategies.py',
    'LICENCES-TIERCES.md', 'SOURCES.md',
    'prompt-optimizer/LICENSE.txt', 'prompt-optimizer/context-planning.ts.txt',
    'prompt-optimizer/context-professional.ts.txt', 'prompt-optimizer/iterate.ts.txt',
    'prompt-optimizer/professional.ts.txt', 'prompt-optimizer/rewrite.ts.txt', 'prompt-optimizer/sources.json',
)
LIMIT = 4 * 1024 * 1024  # far above any shipped file

ADVICE = {
    'download_again': (
        'This repository copy is incomplete. Download it again, then rerun the check from it.',
        'Cette copie du dépôt est incomplète. Télécharge-la de nouveau, puis relance le contrôle depuis elle.'),
    'open_hermes_once': (
        'No Hermes folder found. Open Hermes Desktop once, then rerun. If you set HERMES_HOME, check it.',
        'Aucun dossier Hermès trouvé. Ouvre Hermès une fois, puis relance. Si tu as défini HERMES_HOME, vérifie-le.'),
    'use_default_profile': (
        'HERMES_HOME points to a named profile; the button talks to the default one. Run: unset HERMES_HOME',
        'HERMES_HOME désigne un profil nommé ; le bouton parle au profil par défaut. Lance : unset HERMES_HOME'),
    'move_app_copy': (
        'The app copy was placed by hand and differs. Move desktop-plugins/ameliorer-brouillon (in your '
        'Hermes folder) somewhere else yourself.',
        'La copie de l\'application a été posée à la main et diffère. Déplace toi-même ailleurs '
        'desktop-plugins/ameliorer-brouillon (dans ton dossier Hermès).'),
    'install': (
        'Preview with: python3 -B scripts/install.py   then: python3 -B scripts/install.py install --apply',
        'Regarde avec : python3 -B scripts/install.py   puis : python3 -B scripts/install.py install --apply'),
    'update': (
        'Make sure this repository is the version you want. Preview with: python3 -B scripts/install.py   '
        'then add: install --apply (the current folder is kept in backups).',
        'Vérifie que ce dépôt est bien la version voulue. Regarde avec : python3 -B scripts/install.py   '
        'puis ajoute : install --apply (le dossier actuel est gardé dans les sauvegardes).'),
    'module_link': (
        'The module, or one of its files, is a link (development checkout?). It was not followed. Check it '
        'yourself; nothing was changed.',
        'Le module, ou l\'un de ses fichiers, est un lien (copie de travail ?). Il n\'a pas été suivi. '
        'Vérifie-le toi-même ; rien n\'a changé.'),
    'app_link': (
        'The app copy, or one of its files, is a link. It was not followed. If you did not put it there on '
        'purpose, move it aside, then reopen Hermes.',
        'La copie de l\'application, ou l\'un de ses fichiers, est un lien. Il n\'a pas été suivi. S\'il '
        'n\'est pas voulu, mets-le de côté, puis rouvre Hermès.'),
    'permissions': (
        'A file or folder could not be read (permissions, unusual type or size). Check it in Finder.',
        'Un fichier ou dossier est illisible (droits, type ou taille inhabituels). Vérifie-le dans le Finder.'),
    'reopen_hermes': (
        'Quit Hermes (⌘Q) and reopen it so it refreshes its app copy, then rerun this check.',
        'Quitte Hermès (⌘Q) et rouvre-le pour qu\'il rafraîchisse sa copie, puis relance ce contrôle.'),
    'other_source': (
        'The app copy follows another folder or profile. Reopen Hermes; if this stays, move '
        'desktop-plugins/ameliorer-brouillon aside yourself, then reopen again.',
        'La copie de l\'application suit un autre dossier ou profil. Rouvre Hermès ; si cela persiste, '
        'mets toi-même de côté desktop-plugins/ameliorer-brouillon, puis rouvre.'),
    'check_switches': (
        'Activation is not checked here: in Capabilities › Plugins, the module and its desktop interface '
        'must both be on.',
        'L\'activation n\'est pas contrôlée ici : dans Capacités › Plugins, le module et son interface de '
        'bureau doivent être activés tous les deux.'),
}

PROBLEMS = {
    'missing': ('missing', 'absent'),
    'different': ('different', 'différent'),
    'link': ('link, not followed', 'lien, non suivi'),
    'unreadable': ('unreadable or unusual', 'illisible ou inhabituel'),
    'other_source': ('follows another source', 'suit une autre source'),
    'invalid': ('not a valid marker', 'marqueur non valide'),
}
STATES = {
    'ok': ('complete and in sync', 'complet et synchronisé'),
    'absent': ('absent', 'absent'),
    'incomplete': ('incomplete', 'incomplet'),
    'out_of_sync': ('not in sync', 'non synchronisé'),
    'refused': ('refused (a link)', 'refusé (un lien)'),
    'unreadable': ('unreadable', 'illisible'),
    'unchecked': ('not checked', 'non contrôlé'),
}


def look(base: Path, relative: str, content: bool = True):
    """(problem, bytes) for base/relative, opened one level at a time so that no link is ever followed."""
    parts = relative.split('/')
    opened = []
    try:
        opened.append(os.open(str(base), os.O_RDONLY | os.O_DIRECTORY))
        for position, part in enumerate(parts):
            last = position == len(parts) - 1
            mode = os.stat(part, dir_fd=opened[-1], follow_symlinks=False).st_mode
            if stat.S_ISLNK(mode):
                return 'link', None
            wants_file = last and content
            if not (stat.S_ISREG(mode) if wants_file else stat.S_ISDIR(mode)):
                return 'unreadable', None
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | (0 if wants_file else os.O_DIRECTORY)
            opened.append(os.open(part, flags, dir_fd=opened[-1]))
        if not content:
            return None, None
        if not stat.S_ISREG(os.fstat(opened[-1]).st_mode):
            return 'unreadable', None
        with os.fdopen(os.dup(opened[-1]), 'rb') as stream:
            data = stream.read(LIMIT + 1)
        return ('unreadable', None) if len(data) > LIMIT else (None, data)
    except FileNotFoundError:
        return 'missing', None
    except OSError:
        return 'unreadable', None
    finally:
        for descriptor in opened:
            os.close(descriptor)


def part(state: str, issues=()) -> dict:
    return {'state': state, 'issues': [{'file': name, 'problem': problem} for name, problem in issues]}


def state_of(issues) -> str:
    problems = {problem for _, problem in issues}
    for problem, state in (('link', 'refused'), ('unreadable', 'unreadable'), ('missing', 'incomplete')):
        if problem in problems:
            return state
    return 'out_of_sync' if problems else 'ok'


def folder_part(base: Path, *names: str):
    """None when every level is a plain folder, else the report for the first level that is not."""
    for depth in range(1, len(names) + 1):
        relative = '/'.join(names[:depth])
        problem, _ = look(base, relative, content=False)
        if problem:
            state = {'missing': 'absent', 'link': 'refused'}.get(problem, 'unreadable')
            return part(state, () if problem == 'missing' else [(relative, problem)])
    return None


def check_kit(kit: Path):
    wanted, issues = {}, []
    for name in FILES:
        problem, data = look(kit, f'{ID}/{name}')
        if problem:
            issues.append((name, problem))
        else:
            wanted[name] = data
    return part('incomplete' if issues else 'ok', issues), wanted


def check_module(home: Path, wanted: dict):
    """The installed module, and its interface file when it could be read."""
    blocked = folder_part(home, 'plugins', ID)
    if blocked:
        return blocked, None
    issues, interface = [], None
    for name in FILES:
        problem, data = look(home, f'plugins/{ID}/{name}')
        if problem:
            issues.append((name, problem))
            continue
        if name == INTERFACE:
            interface = data
        if data != wanted[name]:
            issues.append((name, 'different'))
    return part(state_of(issues), issues), interface


def marker_problem(data: bytes, homes) -> str | None:
    """Only two questions are asked of the marker; none of its values is ever shown."""
    try:
        marker = json.loads(data.decode('utf-8-sig'))
        package, source = marker['package'], marker['source']
        if not isinstance(package, str) or not isinstance(source, str) or not source:
            return 'invalid'
    except (ValueError, KeyError, TypeError, RecursionError):
        return 'invalid'
    expected = {os.path.join(str(home), 'plugins', ID, 'desktop') for home in homes}
    return None if package == ID and os.path.normpath(source) in expected else 'other_source'


def check_mirror(homes, installed: bytes | None, shipped: bytes):
    """The copy the app loads. It follows the installed module; without one, compare with this repository."""
    home = homes[0]
    blocked = folder_part(home, 'desktop-plugins', ID)
    if blocked:
        return dict(blocked, compared_with=None)
    issues = []
    problem, data = look(home, f'desktop-plugins/{ID}/plugin.js')
    if problem:
        issues.append(('plugin.js', problem))
    elif data != (shipped if installed is None else installed):
        issues.append(('plugin.js', 'different'))
    problem, data = look(home, f'desktop-plugins/{ID}/{MARKER}')
    problem = problem or marker_problem(data, homes)
    if problem:
        issues.append((MARKER, problem))
    state = state_of(issues)
    if state == 'out_of_sync' and (MARKER, 'invalid') in issues:
        state = 'incomplete'
    compared = 'repository' if installed is None else 'installed_module'
    return dict(part(state, issues), compared_with=compared)


def advise(module: dict, mirror: dict) -> list:
    codes = []
    found = {(issue['file'], issue['problem']) for issue in mirror['issues']}
    unmarked = (MARKER, 'missing') in found or (MARKER, 'invalid') in found
    # Hermes replaces its own stale copies, but never one somebody placed by hand.
    if unmarked and ('plugin.js', 'different') in found:
        codes.append('move_app_copy')
    if module['state'] == 'refused':
        codes.append('module_link')
    elif module['state'] == 'unreadable':
        codes.append('permissions')
    elif module['state'] == 'absent':
        codes.append('install')
    elif module['state'] != 'ok':
        codes.append('update')
    if mirror['state'] == 'refused':
        codes.append('app_link')
    elif mirror['state'] == 'unreadable':
        codes.append('permissions')
    elif (MARKER, 'other_source') in found:
        codes.append('other_source')
    elif mirror['state'] != 'ok' and not (module['state'] == 'absent' and mirror['state'] == 'absent'):
        codes.append('reopen_hermes')
    if module['state'] == 'ok' and mirror['state'] == 'ok':
        codes.append('check_switches')
    return list(dict.fromkeys(codes))


def report(result: str, kit: dict, module=None, mirror=None, codes=(), reason=None) -> dict:
    """The whole export. Fixed words and shipped file names only: no path, date, machine or user text."""
    return {
        'schema': 1,
        'tool': 'prompt-vernier-doctor',
        'result': result,
        'reason': reason,
        'module': module or part('unchecked'),
        'mirror': mirror or dict(part('unchecked'), compared_with=None),
        'kit': kit,
        'advice': [{'code': code, 'en': ADVICE[code][0], 'fr': ADVICE[code][1]} for code in codes],
        'not_checked': ['activation', 'api_key', 'button_working'],
    }


def diagnose() -> dict:
    kit, wanted = check_kit(Path(__file__).resolve().parent.parent)
    if kit['state'] != 'ok':
        return report('kit_incomplete', kit, codes=['download_again'])
    try:
        given = Path(os.path.abspath(os.path.expanduser(os.environ.get('HERMES_HOME') or '~/.hermes')))
        home = given.resolve()
        found = home.is_dir()
    except (OSError, ValueError, RuntimeError):
        found = False
    if not found:
        return report('cannot_check', kit, codes=['open_hermes_once'], reason='no_hermes_folder')
    if home.parent.name == 'profiles':
        return report('cannot_check', kit, codes=['use_default_profile'], reason='named_profile')
    module, interface = check_module(home, wanted)
    mirror = check_mirror((home, given), interface, wanted[INTERFACE])
    codes = advise(module, mirror)
    if module['state'] == mirror['state'] == 'ok':
        result = 'ok'
    elif module['state'] == mirror['state'] == 'absent':
        result = 'not_installed'
    else:
        result = 'needs_attention'
    return report(result, kit, module, mirror, codes)


HEADLINES = {
    'ok': ('Files are complete and in sync.', 'Fichiers complets et synchronisés.'),
    'not_installed': ('Not installed yet. The repository files are all here.',
                      'Pas encore installé. Les fichiers du dépôt sont tous là.'),
    'needs_attention': ('Something needs your attention.', 'Quelque chose demande ton attention.'),
    'kit_incomplete': ('Cannot check: this repository copy is incomplete.',
                       'Contrôle impossible : cette copie du dépôt est incomplète.'),
    'cannot_check': ('Cannot check this install.', 'Impossible de contrôler cette installation.'),
}


def render(data: dict) -> str:
    lines = ['\n  · '.join(HEADLINES[data['result']])]
    for key, en, fr in (('kit', 'Repository', 'Dépôt'), ('module', 'Installed module', 'Module installé'),
                        ('mirror', 'App copy (mirror)', 'Copie de l\'application (miroir)')):
        state, issues = data[key]['state'], data[key]['issues']
        if state == 'unchecked' or key == 'kit' and state == 'ok':
            continue
        lines.append(f'\n{en}: {STATES[state][0]}\n  · {fr} : {STATES[state][1]}')
        for issue in issues:
            words = PROBLEMS[issue['problem']]
            lines.append(f'    - {issue["file"]}: {words[0]} · {words[1]}')
    if data['advice']:
        lines.append('\nWhat to do · Que faire')
        for number, item in enumerate(data['advice'], 1):
            lines.append(f'{number}. {item["en"]}\n   · {item["fr"]}')
    lines.append('\nNot checked: activation, API key, whether the button works.'
                 '\n  · Non contrôlé : activation, clé d\'API, fonctionnement du bouton.')
    return '\n'.join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message: str):  # argparse would echo whatever was typed, a private path included
        self.exit(2, 'Unknown option. Use --json or --help.\n  · Option inconnue. Utilise --json ou --help.\n')


def main() -> int:
    parser = Parser(prog='doctor.py', description=__doc__, allow_abbrev=False,
                    formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--json', action='store_true', help='print the exportable report · rapport exportable')
    arguments = parser.parse_args()
    try:
        data = diagnose()
    except Exception:  # an error message or traceback could carry a private path
        data = report('cannot_check', part('unchecked'), reason='internal_error')
    print(json.dumps(data, indent=2, ensure_ascii=False) if arguments.json else render(data))
    return {'ok': 0, 'not_installed': 1, 'needs_attention': 1}.get(data['result'], 2)


if __name__ == '__main__':
    sys.exit(main())
