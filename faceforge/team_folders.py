"""Team of each face, entered by the user, for sorting exports into team folders.

Stored per face ID in Data/face-teams.json as {"<face id>": {"id": "<team id>", "name": "<team>"}}.
FaceForge does not read teams from the game: only what the user typed is used.
(Not to be confused with faceforge/teams.py, which packs projects into .ffteam archives.)
"""
import json
import os
import re

MAX_ID = 12


def valid_team_id(value):
    value = str(value or '').strip()
    return not value or (value.isascii() and value.isdigit() and len(value) <= MAX_ID)


def load(path):
    try:
        with open(path, encoding='utf-8') as stream:
            data = json.load(stream)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    teams = {}
    for pid, entry in data.items():
        if not (isinstance(pid, str) and pid.isdigit() and isinstance(entry, dict)):
            continue
        tid, name = str(entry.get('id', '')).strip(), str(entry.get('name', '')).strip()
        if (tid or name) and valid_team_id(tid):
            teams[pid] = {'id': tid, 'name': name}
    return teams


def save(path, teams):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as stream:
        json.dump(teams, stream, indent=1, ensure_ascii=False, sort_keys=True)
    os.replace(temporary, path)


def assign(path, face_ids, team_id='', name=''):
    """Give the faces a team; an empty team ID and name removes it."""
    team_id, name = str(team_id or '').strip(), str(name or '').strip()
    if not valid_team_id(team_id):
        raise ValueError('Invalid team ID')
    teams = load(path)
    for pid in face_ids:
        pid = str(pid)
        if not pid.isdigit():
            continue
        if team_id or name:
            teams[pid] = {'id': team_id, 'name': name}
        else:
            teams.pop(pid, None)
    save(path, teams)
    return teams


def known(teams):
    """Distinct (team id, name) pairs, sorted by team ID, then name."""
    pairs = {(entry['id'], entry['name']) for entry in teams.values()}
    return sorted(pairs, key=lambda pair: (not pair[0], int(pair[0]) if pair[0] else 0, pair[1].lower()))


def label(entry):
    if not entry:
        return ''
    if entry['id'] and entry['name']:
        return f"{entry['id']} {entry['name']}"
    return entry['id'] or entry['name']


def folder(entry):
    """Folder of a team, for builds and exports: its name as in the game ("AC Sparta Praha"), the team ID only
    without a name; '' without team."""
    if not entry:
        return ''
    safe = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', ' ', entry.get('name', ''))
    safe = safe.strip(' .')[:60].strip(' .')
    return safe or entry.get('id', '')


def place(root, entry):
    """Name of the team's folder inside root.  A folder made before 0.102.0 ("12_Lok_Leipzig") stays in use as long
    as there is none with the new name, so nothing is built twice or renamed."""
    name = folder(entry)
    if not name:
        return name
    old = re.sub(r'[^\w.-]+', '_', entry.get('name', '')).strip('._')[:60]
    old = '_'.join(part for part in (entry.get('id', ''), old) if part)
    if old != name and not os.path.isdir(os.path.join(root, name)) and os.path.isdir(os.path.join(root, old)):
        return old
    return name


def keep_old_folders(team_batch):
    """Let "Whole team" find folders made before 0.102.0.  Set from outside: team_batch.py has to stay as released,
    or the updater of older installations refuses the new version."""
    def out_folder(out, label, stored):
        parts = [p.strip() for p in str(label).split('/') if p.strip()]
        if not parts:
            return out
        for entry in [{'name': p} for p in parts[:-1][:1]] + [team_batch.entry_for(parts[-1], stored)]:
            name = place(out, entry)
            out = os.path.join(out, name) if name else out
        return out
    team_batch.out_folder = out_folder


def join_scans(scans):
    """[(photo, team)] of several chosen folders; scans: [(folder, [(photo, team)])].  With more than one folder, a
    folder without team sub-folders is a team itself and gives its photos its name.  A photo found twice counts once."""
    joined = {}
    for folder, found in scans:
        own = os.path.basename(os.path.normpath(folder)) if len(scans) > 1 and not any(t for _, t in found) else ''
        for path, team in found:
            joined[path] = joined.get(path) or team or own
    return list(joined.items())
