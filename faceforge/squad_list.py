"""Who still needs a face?  A player list (CSV or text with ID, name, team and maybe a rating) against the finished
faces, the photos in the list and the face folders.  No window code; the list is only read."""
import csv
import io
import json
import os

from .player_match import AUTO, fold

MISSING, PHOTO, BUILT, PACK = 'missing', 'photo', 'built', 'pack'
STATES = (MISSING, PHOTO, BUILT, PACK)
DONE = (BUILT, PACK)
COLUMNS = {'id': ('id', 'playerid', 'spielerid', 'pesid', 'playersid'),
           'name': ('name', 'playername', 'spielername', 'player', 'spieler', 'fullname', 'commonname'),
           'team': ('team', 'teamname', 'club', 'clubname', 'verein', 'mannschaft', 'squad', 'kader'),
           'rating': ('overall', 'overallrating', 'ovr', 'rating', 'staerke', 'gesamt', 'gesamtstaerke')}
LIMIT = 32 * 1024**2


def decode(data):
    if data[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return data.decode('utf-16')
    if b'\0' in data:
        raise ValueError('not a text file (from Excel: save as CSV)')
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        return data.decode('cp1252', 'replace')          # what Excel writes on a German or English Windows


def _table(text):
    lines = [line for line in text.splitlines() if line.strip()]
    if lines and lines[0].lower().startswith('sep=') and len(lines[0].strip()) == 5:      # Excel's own first line
        return list(csv.reader(io.StringIO('\n'.join(lines[1:])), delimiter=lines[0].strip()[4]))
    sample = lines[:20]
    mark = max(';\t,|', key=lambda c: (sum(c in line for line in sample), sum(line.count(c) for line in sample)))
    return list(csv.reader(io.StringIO('\n'.join(lines)), delimiter=mark))


def _is_id(value):
    return value.isascii() and value.isdigit() and int(value) > 0


def _columns(table):
    """({field: column}, first data line).  Without a heading: the first column of numbers is the ID, the first
    two columns of words are name and team."""
    heading = [''.join(fold(cell, umlaut=True)) for cell in table[0]]
    found = {field: next((heading.index(word) for word in words if word in heading), None)
             for field, words in COLUMNS.items()}
    if found['id'] is not None or found['name'] is not None:
        return found, 1
    found, rows = dict.fromkeys(COLUMNS), table[:50]
    for column in range(max(map(len, rows))):
        cells = [row[column].strip() for row in rows if column < len(row) and row[column].strip()]
        if not cells:
            continue
        if all(map(_is_id, cells)):
            if found['id'] is None:
                found['id'] = column
        elif sum(bool(fold(cell)) for cell in cells) > len(cells) / 2:
            field = 'name' if found['name'] is None else 'team'
            if found[field] is None:
                found[field] = column
    return found, 0


def parse(text):
    """[{'id', 'name', 'team', 'rating'}]; ValueError when neither IDs nor names are found."""
    table = [row for row in _table(text) if any(cell.strip() for cell in row)]
    if not table:
        raise ValueError('empty list')
    columns, first = _columns(table)
    if columns['id'] is None and columns['name'] is None:
        raise ValueError('no ID and no name column')
    out, seen = [], set()
    for row in table[first:]:
        def cell(field):
            at = columns[field]
            return row[at].strip() if at is not None and at < len(row) else ''
        pid, rating = cell('id'), cell('rating').replace(',', '.')
        pid = str(int(pid)) if _is_id(pid) else ''
        if not pid and not cell('name'):
            continue
        key = (pid or cell('name').casefold(), cell('team').casefold())
        if key in seen:
            continue
        seen.add(key)
        try:
            number = float(rating)
        except ValueError:
            number = None
        out.append({'id': pid, 'name': cell('name'), 'team': cell('team'),
                    'rating': number if number is not None and 0 <= number < 1000 else None})
    if not out:
        raise ValueError('no players in the list')
    return out


def read(path):
    if os.path.getsize(path) > LIMIT:
        raise ValueError('the file is too large for a player list')
    with open(path, 'rb') as stream:
        return parse(decode(stream.read()))


def complete(players, index):
    """Fill in missing IDs from Player.bin by name (only a single certain hit) and missing names by ID."""
    out = []
    for player in players:
        player = dict(player)
        if not player['id'] and index is not None:
            hit = index.by_name(player['name'])
            if hit['id'] and hit['score'] >= AUTO and hit['status'] == 'auto':
                player['id'] = str(hit['id'])
        elif player['id'] and not player['name'] and index is not None:
            player['name'] = index.players.get(int(player['id']), '')
        out.append(player)
    return out


def from_teams(teams, names=None):
    """The players whose team was entered in the program, as a list to start with."""
    names = names or {}
    return [{'id': pid, 'name': names.get(int(pid), ''), 'team': entry['name'] or entry['id'], 'rating': None}
            for pid, entry in teams.items()]


def adopt_teams(existing, players):
    """The teams of the list for the program's own team file: (all teams, IDs that are new, IDs that change).
    A team already in use keeps its team ID; of a player listed in several teams the first counts, unless he is
    already in one of them."""
    ids = {entry['name'].casefold(): entry for entry in existing.values() if entry['name'] and entry['id']}
    wanted = {}
    for player in players:
        if player['id'] and player['team'].strip():
            wanted.setdefault(player['id'], []).append(player['team'].strip())
    out, new, changed = dict(existing), [], []
    for pid, names in wanted.items():
        old = existing.get(pid)
        if old and old['name'].casefold() in (name.casefold() for name in names):
            continue
        known = ids.get(names[0].casefold())
        out[pid] = dict(known) if known else {'id': '', 'name': names[0]}
        (changed if old else new).append(pid)
    return out, new, changed


def face_ids(folder, depth=0):
    """IDs of the face folders <id>/#Win/face.fpk in a folder, and up to `depth` levels of sub-folders (teams)."""
    found = set()
    try:
        entries = [e for e in os.scandir(folder) if e.is_dir()]
    except OSError:
        return found
    for entry in entries:
        if entry.name.isascii() and entry.name.isdigit():
            if os.path.isfile(os.path.join(entry.path, '#Win', 'face.fpk')):
                found.add(entry.name)
        elif depth and not entry.name.startswith(('_', '#', '.')):
            found |= face_ids(entry.path, depth - 1)
    return found


def compare(players, built, photos, packs):
    """The players with 'state', the strongest first (without ratings by name)."""
    out = []
    for player in players:
        pid = player['id']
        state = (BUILT if pid in built else PACK if pid in packs else PHOTO if pid in photos else MISSING) \
            if pid else MISSING
        out.append(dict(player, state=state))
    return sorted(out, key=lambda p: (p['rating'] is None, -(p['rating'] or 0), p['name'].casefold(), p['id']))


def teams(players):
    """[(team, finished, all)]: by name, players without a team last."""
    count = {}
    for player in players:
        entry = count.setdefault(player['team'], [0, 0])
        entry[0] += player['state'] in DONE
        entry[1] += 1
    return [(team, *numbers) for team, numbers in sorted(count.items(), key=lambda i: (not i[0], i[0].casefold()))]


def write_csv(path, players):
    """For Excel and for reading the list in again.  Texts that a spreadsheet would run as a formula are defused."""
    def safe(value):
        return "'" + value if value[:1] in ('=', '+', '-', '@') else value
    with open(path, 'w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, delimiter=';')
        writer.writerow(('ID', 'Name', 'Team', 'Overall'))
        for p in players:
            writer.writerow((p['id'], safe(p['name']), safe(p['team']),
                             '' if p['rating'] is None else f"{p['rating']:g}"))


def store(path, players):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as stream:
        json.dump(players, stream, ensure_ascii=False)
    os.replace(path + '.tmp', path)


def load(path):
    try:
        with open(path, encoding='utf-8') as stream:
            data = json.load(stream)
        return [{'id': str(p['id']), 'name': str(p['name']), 'team': str(p['team']), 'rating': p['rating']}
                for p in data if p['rating'] is None or isinstance(p['rating'], (int, float))]
    except (OSError, ValueError, TypeError, KeyError):
        return []
