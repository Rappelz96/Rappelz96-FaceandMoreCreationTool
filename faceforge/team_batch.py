"""Batch by team (no window): which photos belong to which team, and what would be built.

A sub-folder of the chosen folder is a team.  Faces are built to <output>/<team folder>/<player ID>;
the team names come from the folders or the user - FaceForge does not read clubs from the game."""
import os

from . import team_folders

# state of a photo in the preview; only BUILD states are built
READY, OWN_ID, BUILT, UNCLEAR, TWICE, NO_FACE = 'ready', 'new', 'built', 'unclear', 'twice', 'noface'


def scan(folder, extensions):
    """[(photo path, team)] of the folder and its sub-folders (one level); team '' for loose photos."""
    found = []

    def photos(where, team):
        with os.scandir(where) as entries:
            for entry in sorted(entries, key=lambda e: e.name.lower()):
                if entry.is_file() and entry.name.lower().endswith(tuple(extensions)):
                    found.append((os.path.normpath(entry.path), team))
                elif not team and entry.is_dir() and not entry.name.startswith('.'):
                    photos(entry.path, entry.name.strip())

    photos(folder, '')
    return found


def used_ids(out):
    """Face IDs present in the output folder, directly or inside a team folder."""
    ids = set()
    if not os.path.isdir(out):
        return ids
    with os.scandir(out) as entries:
        for entry in entries:
            if not entry.is_dir():
                continue
            if entry.name.isdigit():
                ids.add(entry.name)
                continue
            try:
                with os.scandir(entry.path) as inner:
                    ids.update(e.name for e in inner if e.name.isdigit() and e.is_dir())
            except OSError:
                pass
    return ids


def entry_for(name, stored):
    """Team entry of a name; a team already in use keeps its team ID."""
    name = name.strip()
    tid = next((a for a, b in team_folders.known(stored) if a and b.casefold() == name.casefold()), '')
    return {'id': tid, 'name': name} if name else None


def out_folder(out, team, stored):
    sub = team_folders.folder(entry_for(team, stored))
    return os.path.join(out, sub) if sub else out


def plan(rows, out, stored, rebuild=False):
    """rows: [(key, row)] with row['team'].  Returns [(key, row, state, build?, output folder)]."""
    seen, result = set(), []
    for key, row in rows:
        pid = str(row.get('id', ''))
        folder = out_folder(out, row.get('team', ''), stored)
        check = row.get('check')
        if check and any(code == 'no_face' for code, _values in check[1]):
            state = NO_FACE
        elif (row.get('match') or {}).get('status') in ('ambiguous', 'unsure'):
            state = UNCLEAR
        elif pid and pid in seen:
            state = TWICE
        elif pid and os.path.isfile(os.path.join(folder, pid, '#Win', 'face.fpk')):
            state = BUILT
        else:
            state = READY if pid else OWN_ID
        if pid and state != NO_FACE:
            seen.add(pid)
        build = state in (READY, OWN_ID) or (state == BUILT and rebuild)
        result.append((key, row, state, build, folder))
    return result
