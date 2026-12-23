"""Game Integration Center: find mod folders and install faces into one with a journal for rollback.

Nothing here runs without the user choosing a mod folder and confirming; every install is journaled and can be undone."""
import json
import os
import shutil
import time
import uuid
from pathlib import Path

FACE_PATH = Path('Asset/model/character/face/real')
MINI_PATH = Path('common/render/symbol/player')
JOURNAL_NAME = 'faceforge-installs'


def mod_folders(livecpk):
    """Mod folders (livecpk/<Mod>) below a livecpk folder."""
    livecpk = Path(livecpk)
    if not livecpk.is_dir():
        return []
    return sorted(p for p in livecpk.iterdir() if p.is_dir())


def find_livecpk(roots, max_depth=4, limit=20):
    """livecpk folders that sit inside a SiderAddons folder, searched below the given roots."""
    found = []
    for root in roots:
        root = Path(root)
        if not root.is_dir():
            continue
        base = len(root.parts)
        for current, dirs, _files in os.walk(root):
            depth = len(Path(current).parts) - base
            dirs[:] = [d for d in dirs if depth < max_depth and not d.startswith(('$', '.'))
                       and d.lower() not in ('windows', 'node_modules', 'program files', 'program files (x86)')]
            if Path(current).name.lower() == 'livecpk' and Path(current).parent.name.lower() == 'sideraddons':
                found.append(Path(current))
                dirs[:] = []
                if len(found) >= limit:
                    return found
    return found


def default_roots():
    """Drive roots and common game folders; only existing ones."""
    letters = [Path(f'{c}:/') for c in 'CDEFGH']
    extra = [Path(os.environ.get('ProgramFiles(x86)', 'C:/Program Files (x86)')) / 'Steam' / 'steamapps' / 'common']
    return [p for p in letters + extra if p.is_dir()]


def plan(rows, mod_root):
    """What an install would write: list of dicts (id, face_src, face_dst, mini_src, mini_dst, replaces)."""
    mod_root = Path(mod_root)
    items = []
    for row in rows:
        pid = str(row['id'])
        if not pid.isdigit():
            raise ValueError('Invalid player ID')
        src = Path(row['out']) / pid
        dst = mod_root / FACE_PATH / pid
        mini = Path(row['out']) / 'minifaces' / f'player_{pid}.dds'
        mini_dst = mod_root / MINI_PATH / f'{pid}.dds'
        items.append({'id': pid, 'face_src': src, 'face_dst': dst, 'mini_src': mini if mini.is_file() else None,
                      'mini_dst': mini_dst, 'replaces': dst.exists() or (mini.is_file() and mini_dst.exists())})
    return items


def is_built(row):
    return (Path(row['out']) / str(row['id']) / '#Win/face.fpk').is_file()


def sider_of(mod_root):
    """The Sider folder a mod folder belongs to (<sider>/livecpk/<Mod> with a sider.ini), else None."""
    mod_root = Path(mod_root)
    sider = mod_root.parent.parent
    return sider if mod_root.parent.name.lower() == 'livecpk' and (sider / 'sider.ini').is_file() else None


def resolve_mod(text):
    """The mod folder meant by what was entered: an existing folder, the Sider folder itself (then its FaceForge
    mod), or a mod folder of a Sider installation that does not exist yet. None if it is none of these."""
    if not str(text).strip():
        return None
    path = Path(str(text).strip())
    if (path / 'sider.ini').is_file():
        return path / 'livecpk' / 'FaceForge'
    return path if path.is_dir() or sider_of(path) else None


def default_mod(sider_dir):
    """<sider>/livecpk/FaceForge as text, or '' without a sider.ini."""
    return str(Path(sider_dir) / 'livecpk' / 'FaceForge') if sider_dir and (Path(sider_dir) / 'sider.ini').is_file() else ''


def root_line(mod_root):
    return f'cpk.root = ".\\livecpk\\{Path(mod_root).name}"'


def _ini_lines(sider):
    # latin-1 keeps every byte of the file as it is
    return (Path(sider) / 'sider.ini').read_bytes().decode('latin-1').splitlines()


def missing_root(sider, mod_root):
    """True if sider.ini does not load the mod folder yet."""
    wanted = 'livecpk\\' + Path(mod_root).name.encode('utf-8').decode('latin-1').lower()
    for line in _ini_lines(sider):
        key, _, value = line.removeprefix('\xef\xbb\xbf').partition('=')
        if key.strip().lower() == 'cpk.root' and value.strip().strip('"').rstrip('\\/').lower().replace('/', '\\').endswith(wanted):
            return False
    return True


def add_root(sider, mod_root):
    """Enter the mod first into sider.ini (Sider uses the first root that has a file). Returns the backup path."""
    ini = Path(sider) / 'sider.ini'
    backup = ini.with_name(f"sider.ini.vor-FaceForge-{time.strftime('%Y%m%d-%H%M%S')}.bak")
    shutil.copy2(ini, backup)
    lines = _ini_lines(sider)
    index = next((i for i, line in enumerate(lines)
                  if line.removeprefix('\xef\xbb\xbf').strip().startswith('cpk.root')), len(lines))
    lines.insert(index, root_line(mod_root).encode('utf-8').decode('latin-1'))
    ini.write_bytes(('\r\n'.join(lines) + '\r\n').encode('latin-1'))
    return backup


def journal_folder(mod_root):
    return Path(mod_root) / JOURNAL_NAME


def install(rows, mod_root, progress=None):
    """Copy faces (and miniface images) into the mod. Existing targets are moved into the journal folder first.
    All-or-nothing: on any error everything already done is rolled back. Returns the journal path."""
    mod_root = Path(mod_root)
    items = plan(rows, mod_root)
    for item in items:
        if not (item['face_src'] / '#Win/face.fpk').is_file():
            raise FileNotFoundError(item['face_src'] / '#Win/face.fpk')
    stamp = time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:6]
    folder = journal_folder(mod_root) / stamp
    folder.mkdir(parents=True)
    entries = []
    journal = folder / 'journal.json'

    def save():
        journal.write_text(json.dumps({'mod': str(mod_root), 'date': stamp, 'entries': entries}, indent=1), encoding='utf-8')

    try:
        for index, item in enumerate(items):
            entry = {'id': item['id'], 'face': str(item['face_dst']), 'face_backup': None,
                     'mini': None, 'mini_backup': None}
            entries.append(entry)
            dst = item['face_dst']
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                backup = folder / 'faces' / item['id']
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dst), str(backup))
                entry['face_backup'] = str(backup)
            save()
            shutil.copytree(item['face_src'], dst)
            if item['mini_src']:
                mini_dst = item['mini_dst']
                mini_dst.parent.mkdir(parents=True, exist_ok=True)
                entry['mini'] = str(mini_dst)
                if mini_dst.exists():
                    backup = folder / 'minifaces' / mini_dst.name
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(mini_dst), str(backup))
                    entry['mini_backup'] = str(backup)
                save()
                shutil.copy2(item['mini_src'], mini_dst)
            save()
            if progress:
                progress(index + 1, len(items))
    except Exception:
        undo(journal)
        raise
    return journal


def undo(journal):
    """Restore the state before the install the journal belongs to. Safe to run twice."""
    journal = Path(journal)
    data = json.loads(journal.read_text(encoding='utf-8'))
    for entry in reversed(data['entries']):
        face = Path(entry['face'])
        if entry.get('face_backup') or face.exists():
            if face.exists():
                shutil.rmtree(face)
        if entry.get('face_backup') and Path(entry['face_backup']).exists():
            shutil.move(entry['face_backup'], str(face))
        if entry.get('mini'):
            mini = Path(entry['mini'])
            if mini.exists():
                mini.unlink()
            if entry.get('mini_backup') and Path(entry['mini_backup']).exists():
                shutil.move(entry['mini_backup'], str(mini))
    data['undone'] = True
    journal.write_text(json.dumps(data, indent=1), encoding='utf-8')
    return data


def installs(mod_root):
    """Journals of earlier installs, newest first: (path, data)."""
    result = []
    for path in sorted(journal_folder(mod_root).glob('*/journal.json'), reverse=True):
        try:
            result.append((path, json.loads(path.read_text(encoding='utf-8'))))
        except (OSError, ValueError):
            continue
    return result
