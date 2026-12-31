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
A run that was cut short is finished by the next one, whichever action you choose.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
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
    pending = []
    for path in sorted(backups.glob('*/receipt.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            readable = isinstance(data['installed'], dict) and isinstance(data['had_previous'], bool)
            restored = data['restored']
        except (ValueError, KeyError, TypeError):
            readable = False
        if not readable or path.is_symlink() or path.parent.is_symlink():
            raise stop(f'Unreadable receipt: {path}. To go on without it, move its folder out of the backups yourself.',
                       f'Reçu illisible : {path}. Pour continuer sans lui, sors toi-même son dossier des sauvegardes.')
        if not restored:
            pending.append(path)
    return pending


def write_receipt(path: Path, data: dict) -> None:
    temporary = path.with_suffix('.tmp')
    with temporary.open('w', encoding='utf-8') as file:
        file.write(json.dumps(data, indent=2) + '\n')
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary, path)


def new_slot(backups: Path) -> Path:
    stamp, first = time.strftime('%Y%m%d-%H%M%S'), 1
    # Names give the order of undoing: never go below the last one, even if the clock was set back.
    last = max((p.name for p in backups.iterdir() if re.fullmatch(r'\d{8}-\d{6}-\d{3}', p.name)), default='')
    if last[:15] >= stamp:
        stamp, first = last[:15], int(last[16:]) + 1
    for number in range(first, 1000):
        slot = backups / f'{stamp}-{number:03d}'
        try:
            slot.mkdir(mode=0o700)
            return slot
        except FileExistsError:
            continue
    raise stop('Too many backups for the same second.', 'Trop de sauvegardes dans la même seconde.')


def left_over(slot: Path, target: Path, receipt: dict) -> str | None:
    """What a run cut short left to do: 'put back' the kept folder, only 'close' the receipt, or None.

    install moves target → previous, then staged → target; restore moves target → removed, then previous → target.
    So `staged` still there means an unfinished install, and `removed` there means a restore had begun.
    """
    cut = (slot / 'staged').is_dir() or (slot / 'removed').is_dir()
    if (slot / 'previous').is_dir():
        return 'put back' if cut and not os.path.lexists(target) else None
    if not receipt['had_previous']:
        return 'close' if cut else None
    # The folder that was there before is no longer kept: fine only if it is the one in place.
    if cut and target.is_dir() and inventory(target) != receipt['installed']:
        return 'close'
    return None


def check_kept(previous: Path, receipt: dict) -> None:
    """Refuse a kept folder that is missing, is a link, or changed since it was set aside."""
    if previous.is_symlink() or not previous.is_dir():
        raise stop(f'The kept folder is missing: {previous}. Nothing changed.', f'Le dossier gardé manque : {previous}. Rien n\'a changé.')
    found = inventory(previous)
    if 'previous' not in receipt:
        say('Receipt from 1.1.1 or earlier: the kept folder cannot be compared with its original.',
            'Reçu 1.1.1 ou antérieur : le dossier gardé ne peut pas être comparé à son original.')
    elif found != receipt['previous']:
        raise stop(f'The kept folder was changed since it was set aside: {previous}. Nothing changed. Check it and put it back yourself, or move {previous.parent} out of the backups to go on without it.',
                   f'Le dossier gardé a changé depuis sa mise de côté : {previous}. Rien n\'a changé. Vérifie-le et remets-le toi-même, ou sors {previous.parent} des sauvegardes pour continuer sans lui.')


def settle(target: Path, backups: Path, apply: bool) -> Path:
    """Before an install, finish a run cut short. Returns the folder to be replaced (in a dry run, where it is now)."""
    try:
        pending = receipts(backups)
        if not pending:
            return target
        slot, receipt = pending[-1].parent, json.loads(pending[-1].read_text(encoding='utf-8'))
        step, previous = left_over(slot, target, receipt), slot / 'previous'
        if step == 'put back':
            check_kept(previous, receipt)
    except Stop as reason:
        # Nothing is lost by going on: what is kept stays in the backups, and a restore will refuse it again.
        print(reason)
        say('The install goes on without it; it stays in the backups.', 'La pose continue sans lui ; il reste dans les sauvegardes.')
        return target
    if step is None:
        return target
    say('The last run was cut short. It is finished first' + (': the previous folder goes back in place.' if step == 'put back' else '.'),
        'La dernière opération a été coupée. Elle est terminée d\'abord' + (' : le dossier précédent reprend sa place.' if step == 'put back' else '.'))
    if not apply:
        return previous if step == 'put back' else target
    if step == 'put back':
        os.rename(previous, target)
    write_receipt(pending[-1], {**receipt, 'restored': True})
    return target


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
    current = settle(target, backups, apply)
    present = current.is_dir()
    before = inventory(current) if present else {}
    if present and before == wanted:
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
    if present:
        receipt['previous'] = before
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
    if left_over(slot, target, receipt) == 'close':
        say(f'The last run was cut short with every folder already in place. {target} stays as it is.',
            f'La dernière opération a été coupée, les dossiers étant déjà en place. {target} reste tel quel.')
        if not apply:
            say('Dry run: nothing written. Add --apply.', 'Essai à blanc : rien n\'a été écrit. Ajoute --apply.')
            return
        write_receipt(pending[-1], {**receipt, 'restored': True})
        say('Done. Run restore again to go one step further back.', 'C\'est fait. Relance restore pour revenir encore d\'un cran.')
        return
    if receipt['had_previous']:
        check_kept(previous, receipt)
    removed, number = slot / 'removed', 1
    while os.path.lexists(removed):
        number += 1
        removed = slot / f'removed-{number}'
    if target.is_dir() and inventory(target) != receipt['installed']:
        say(f'The installed folder was modified since. It will be kept whole in {removed}.',
            f'Le dossier posé a été modifié depuis. Il sera gardé en entier dans {removed}.')
    say('Put the previous folder back.' if receipt['had_previous'] else f'Take {target} out (there was nothing before).',
        'Remettre le dossier précédent.' if receipt['had_previous'] else 'Retirer le module (il n\'y avait rien avant).')
    if not apply:
        say('Dry run: nothing written. Add --apply.', 'Essai à blanc : rien n\'a été écrit. Ajoute --apply.')
        return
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
    say('Done. ' + (f'What was removed is in {removed}. ' if moved else '') + 'Quit and reopen Hermes.',
        'C\'est fait. ' + (f'Ce qui a été retiré est dans {removed}. ' if moved else '') + 'Quitte et rouvre Hermès.')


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
