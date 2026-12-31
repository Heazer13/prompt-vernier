#!/usr/bin/env python3
"""Reversible local install of the Prompt Vernier plugin · Pose réversible du module Prompt Vernier.

    python3 scripts/install.py                     show what would happen, write nothing
    python3 scripts/install.py install --apply     install or update (the previous folder is kept)
    python3 scripts/install.py restore             show what would be undone, write nothing
    python3 scripts/install.py restore --apply     undo the last install not yet undone

Standard library only. No network. Only touches HERMES_HOME (default ~/.hermes):
plugins/ameliorer-brouillon and backups/prompt-vernier. Never reads or writes .env, config.yaml,
conversations or logs. Nothing is deleted: a folder that is replaced or removed is moved to backups.
Enabling the plugin stays your step, with `hermes plugins enable`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

ID = 'ameliorer-brouillon'
SOURCE = Path(__file__).resolve().parent.parent / ID
IGNORED = ('__pycache__', '.DS_Store', '.git')


class Stop(Exception):
    """A reason to change nothing."""


def say(en: str, fr: str) -> None:
    print(f'{en}\n  · {fr}')


def stop(en: str, fr: str) -> Stop:
    return Stop(f'{en}\n  · {fr}')


def inventory(folder: Path) -> dict[str, str]:
    """Relative path → sha256. Links are refused: they could point anywhere."""
    found = {}
    for path in sorted(folder.rglob('*')):
        relative = path.relative_to(folder)
        if any(part in IGNORED for part in relative.parts) or path.suffix == '.pyc':
            continue
        if path.is_symlink():
            raise stop(f'Link refused: {path}', f'Lien refusé : {path}')
        if path.is_file():
            found[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def home() -> Path:
    folder = Path(os.environ.get('HERMES_HOME') or Path.home() / '.hermes').expanduser().resolve()
    if not folder.is_dir():
        raise stop(f'No Hermes folder at {folder}. Open Hermes Desktop once, then retry.',
                   f'Pas de dossier Hermès à {folder}. Ouvre Hermès une fois, puis recommence.')
    if folder.parent.name == 'profiles':
        raise stop('HERMES_HOME points to a named profile. The button talks to the default profile: unset HERMES_HOME.',
                   'HERMES_HOME désigne un profil nommé. Le bouton parle au profil par défaut : retire HERMES_HOME.')
    return folder


def source_inventory() -> dict[str, str]:
    for required in ('plugin.yaml', '__init__.py', 'desktop/plugin.js'):
        if not (SOURCE / required).is_file():
            raise stop(f'Incomplete source folder: {SOURCE / required} is missing.',
                       f'Dossier source incomplet : {SOURCE / required} manque.')
    return inventory(SOURCE)


def receipts(backups: Path) -> list[Path]:
    """Installs not yet undone, oldest first."""
    return sorted(p for p in backups.glob('*/receipt.json') if not json.loads(p.read_text(encoding='utf-8'))['restored'])


def write_receipt(path: Path, data: dict) -> None:
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    os.replace(temporary, path)


def new_slot(backups: Path) -> Path:
    stamp = time.strftime('%Y%m%d-%H%M%S')
    for number in range(1, 1000):
        slot = backups / f'{stamp}-{number:03d}'
        try:
            slot.mkdir(mode=0o700)
            return slot
        except FileExistsError:
            continue
    raise stop('Too many backups for the same second.', 'Trop de sauvegardes dans la même seconde.')


def warn_hand_copy(root: Path) -> None:
    copy = root / 'desktop-plugins' / ID
    if (copy / 'plugin.js').is_file() and not (copy / '.hermes-package.json').is_file():
        say(f'Warning: {copy} was placed by hand. Hermes keeps it instead of the plugin\'s own interface. Move it aside yourself.',
            f'Attention : {copy} a été posé à la main. Hermès le garde à la place de l\'interface du module. Mets-le de côté toi-même.')


def install(apply: bool) -> None:
    root, wanted = home(), source_inventory()
    target = root / 'plugins' / ID
    backups = root / 'backups' / 'prompt-vernier'
    warn_hand_copy(root)
    if target.is_symlink() or target.exists() and not target.is_dir():
        raise stop(f'{target} is a link or a file (development checkout?). Nothing changed.',
                   f'{target} est un lien ou un fichier (copie de travail ?). Rien n\'a changé.')
    present = target.is_dir()
    if present and inventory(target) == wanted:
        say(f'Already installed and identical: {target}. Nothing to do.', 'Déjà posé à l\'identique. Rien à faire.')
        return
    action = 'Update' if present else 'Install'
    say(f'{action}: {len(wanted)} files from {SOURCE} to {target}',
        f'{"Mise à jour" if present else "Pose"} : {len(wanted)} fichiers vers {target}')
    if present:
        say(f'The current folder is kept under {backups}', f'Le dossier actuel est gardé sous {backups}')
    if not apply:
        say('Dry run: nothing written. Add --apply.', 'Essai à blanc : rien n\'a été écrit. Ajoute --apply.')
        return
    backups.mkdir(mode=0o700, parents=True, exist_ok=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    slot = new_slot(backups)
    staged, previous = slot / 'staged', slot / 'previous'
    # Staged outside plugins/ so Hermes never discovers a half-copied or duplicate plugin.
    shutil.copytree(SOURCE, staged, ignore=shutil.ignore_patterns(*IGNORED, '*.pyc'))
    if inventory(staged) != wanted:
        raise stop('The copy differs from the source. Nothing changed.', 'La copie diffère de la source. Rien n\'a changé.')
    receipt = {'installed': wanted, 'had_previous': present, 'restored': False}
    write_receipt(slot / 'receipt.json', receipt)
    try:
        if present:
            os.rename(target, previous)
        os.rename(staged, target)
    except OSError:
        if previous.is_dir() and not target.exists():
            os.rename(previous, target)
        write_receipt(slot / 'receipt.json', {**receipt, 'restored': True})
        raise
    say('Done.', 'C\'est fait.')
    say(f'Next: hermes -p default plugins enable {ID}, then quit and reopen Hermes.',
        f'Ensuite : hermes -p default plugins enable {ID}, puis quitte et rouvre Hermès.')


def restore(apply: bool) -> None:
    root = home()
    target = root / 'plugins' / ID
    backups = root / 'backups' / 'prompt-vernier'
    pending = receipts(backups) if backups.is_dir() else []
    if not pending:
        say('Nothing to undo: no pending install made by this script.', 'Rien à défaire : aucune pose de ce script en attente.')
        return
    slot = pending[-1].parent
    receipt = json.loads(pending[-1].read_text(encoding='utf-8'))
    previous = slot / 'previous'
    if target.is_symlink():
        raise stop(f'{target} is a link. Nothing changed.', f'{target} est un lien. Rien n\'a changé.')
    if receipt['had_previous'] and not previous.is_dir():
        raise stop(f'The kept folder is missing: {previous}. Nothing changed.', f'Le dossier gardé manque : {previous}. Rien n\'a changé.')
    if target.is_dir() and inventory(target) != receipt['installed']:
        say(f'The installed folder was modified since. It will be kept whole in {slot / "removed"}.',
            'Le dossier posé a été modifié depuis. Il sera gardé en entier.')
    say('Put the previous folder back.' if receipt['had_previous'] else f'Take {target} out (there was nothing before).',
        'Remettre le dossier précédent.' if receipt['had_previous'] else 'Retirer le module (il n\'y avait rien avant).')
    if not apply:
        say('Dry run: nothing written. Add --apply.', 'Essai à blanc : rien n\'a été écrit. Ajoute --apply.')
        return
    removed = slot / 'removed'
    moved = target.is_dir()
    try:
        if moved:
            os.rename(target, removed)
        if receipt['had_previous']:
            os.rename(previous, target)
    except OSError:
        if moved and not target.exists():
            os.rename(removed, target)
        raise
    write_receipt(slot / 'receipt.json', {**receipt, 'restored': True})
    say(f'Done. What was removed is in {removed}. Quit and reopen Hermes.',
        'C\'est fait. Ce qui a été retiré reste dans les sauvegardes. Quitte et rouvre Hermès.')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', nargs='?', choices=('install', 'restore'), default='install')
    parser.add_argument('--apply', action='store_true', help='write the change (default: show only) · écrire (défaut : montrer)')
    arguments = parser.parse_args()
    try:
        (install if arguments.action == 'install' else restore)(arguments.apply)
    except Stop as reason:
        print(reason, file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError) as error:
        print(f'Failed, check the folders above · Échec, vérifie les dossiers ci-dessus : {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
