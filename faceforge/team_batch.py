"""Batch by team (no window): which photos belong to which team, and what would be built.

A sub-folder of the chosen folder is a team, a second level is league/team (the team is then "League/Team").
Faces are built to <output>/<team folder>/<player ID>, with leagues <output>/<league>/<team folder>/<player ID>;
the team names come from the folders or the user - FaceForge does not read clubs from the game."""
import os

from . import team_folders

# state of a photo in the preview; only BUILD states are built
READY, OWN_ID, BUILT, UNCLEAR, TWICE, NO_FACE = 'ready', 'new', 'built', 'unclear', 'twice', 'noface'


def scan(folder, extensions):
    """[(photo path, team)]: loose photos (team ''), team folders, league/team folders (two levels)."""
    found = []

    def photos(where, names):
        with os.scandir(where) as entries:
            for entry in sorted(entries, key=lambda e: e.name.lower()):
                if entry.is_file() and entry.name.lower().endswith(tuple(extensions)):
                    found.append((os.path.normpath(entry.path), '/'.join(names)))
                elif len(names) < 2 and entry.is_dir() and not entry.name.startswith('.'):
                    photos(entry.path, [*names, entry.name.strip()])

    photos(folder, [])
    return found


def used_ids(out):
    """Face IDs present in the output folder, directly or inside team or league/team folders."""
    ids = set()

    def look(where, depth):
        try:
            with os.scandir(where) as entries:
                for entry in entries:
                    if not entry.is_dir():
                        continue
                    if entry.name.isdigit():
                        ids.add(entry.name)
                    elif depth < 2:
                        look(entry.path, depth + 1)
        except OSError:
            pass

    look(out, 0)
    return ids


def entry_for(name, stored):
    """Team entry of a name; a team already in use keeps its team ID."""
    name = name.strip().rstrip('/').rsplit('/', 1)[-1].strip()      # "League/Team": the team counts
    tid = next((a for a, b in team_folders.known(stored) if a and b.casefold() == name.casefold()), '')
    return {'id': tid, 'name': name} if name else None


def out_folder(out, team, stored):
    parts = [p.strip() for p in team.split('/') if p.strip()]
    if not parts:
        return out
    for entry in [{'name': p} for p in parts[:-1][:1]] + [entry_for(parts[-1], stored)]:    # one league level
        name = team_folders.place(out, entry)
        out = os.path.join(out, name) if name else out
    return out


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
