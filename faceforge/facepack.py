"""A face pack ready to share: the game files of the faces, their minifaces, an overview picture, the player list
and instructions in German and English, all in one ZIP.  No window code; the faces are only read."""
import io
import os
import re
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from .miniface_studio import miniface_path
from .pack_zip import TYPES
from .squad import front_view

FACES = 'Asset/model/character/face/real'
MINIFACES = 'Minifaces/common/render/symbol/player'      # the place export_player uses
RESERVED = {'con', 'prn', 'aux', 'nul', *(f'{p}{n}' for p in ('com', 'lpt') for n in range(1, 10))}
MOST = 120                                               # faces on the overview picture
TILE, GAP, HEAD = 180, 12, 90

GERMAN = '''{name}
{line}
{about}
Faces: {count}   Minifaces: {minis}
Für PES 2021 / Football Life

INSTALLATION MIT SIDER
1. Entpacke den Ordner "{folder}" aus dieser ZIP-Datei in den Ordner "livecpk" von Sider.
2. Öffne die Datei "sider.ini" und trage bei den anderen cpk.root-Zeilen ein:

{roots}

3. Prüfe, dass in der sider.ini "livecpk.enabled = 1" steht, und starte das Spiel über Sider.

Zeilen weiter oben haben Vorrang vor Zeilen weiter unten. Zeigt das Spiel ein anderes Face,
setze die neuen Zeilen nach oben.

ENTFERNEN
Lösche die Zeilen aus der sider.ini und den Ordner "{folder}" aus "livecpk".

INHALT
players.csv enthält ID, Name und Team aller Faces. preview.png zeigt sie als Bild.
Die Faces gehören zu den Spieler-IDs in der Liste. Nutzt du eine Datenbank mit anderen IDs,
passen sie nicht.

Erstellt mit dem Rappelz96 FaceandMore CreationTool {version}.
'''
ENGLISH = '''{name}
{line}
{about}
Faces: {count}   Minifaces: {minis}
For PES 2021 / Football Life

INSTALLATION WITH SIDER
1. Unpack the folder "{folder}" from this ZIP into the "livecpk" folder of Sider.
2. Open "sider.ini" and add to the other cpk.root lines:

{roots}

3. Check that "sider.ini" says "livecpk.enabled = 1" and start the game through Sider.

Lines further up win over lines further down. If the game shows another face, move the new
lines to the top.

REMOVING
Delete the lines from sider.ini and the folder "{folder}" from "livecpk".

CONTENTS
players.csv lists ID, name and team of every face. preview.png shows them as a picture.
The faces belong to the player IDs in the list. They do not fit a database with other IDs.

Made with Rappelz96 FaceandMore CreationTool {version}.
'''


def folder_name(name):
    """The pack's name as a folder that works on every Windows and inside sider.ini."""
    safe = re.sub(r'[\\/:*?"<>|;#\x00-\x1f]+', ' ', name)
    safe = re.sub(r'\s+', ' ', safe).strip(' .')[:60].strip(' .')
    if not safe:
        return 'Facepack'
    return safe + '_' if safe.split('.')[0].casefold() in RESERVED else safe


def face_files(row):
    """[(file, path inside the face folder)] of what belongs to the game: no backups, no working files."""
    root = Path(row['out']) / row['id']
    found = []
    for path in sorted(root.rglob('*')):
        inner = path.relative_to(root)
        if path.is_file() and inner.parts[0].casefold() in ('#win', 'sourceimages') and path.suffix.lower() in TYPES:
            found.append((path, inner.as_posix()))
    return found


def _font(size):
    from PIL import ImageFont
    for name in ('segoeui.ttf', 'arial.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def _fitted(draw, text, font, width):
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + '\u2026', font=font) > width:
        text = text[:-1]
    return text + '\u2026'


def overview(rows, title, subtitle=''):
    """The finished faces with their names in one picture, or None without any preview.  Shows only the built faces,
    never the photos they were made from."""
    from PIL import Image, ImageDraw
    pictures = []
    for row in rows:
        if len(pictures) == MOST:
            break
        try:
            with Image.open(os.path.join(row['out'], row['id'] + '_vorschau.png')) as image:
                pictures.append((front_view(image.convert('RGB')).resize((TILE, TILE), Image.LANCZOS),
                                 row.get('name') or row['id']))
        except (OSError, ValueError):
            continue
    if not pictures:
        return None
    columns = min(10, max(4, round(len(pictures) ** 0.5 * 1.3)))
    lines = -(-len(pictures) // columns)
    sheet = Image.new('RGB', (GAP + columns * (TILE + GAP), HEAD + lines * (TILE + 34) + GAP), (22, 27, 38))
    draw = ImageDraw.Draw(sheet)
    large, small = _font(34), _font(17)
    room = sheet.width - 2 * GAP
    draw.text((GAP, 10), _fitted(draw, title, large, room), font=large, fill=(245, 247, 250))
    draw.text((GAP, 56), _fitted(draw, subtitle, small, room), font=small, fill=(170, 180, 195))
    for number, (picture, name) in enumerate(pictures):
        x, y = GAP + number % columns * (TILE + GAP), HEAD + number // columns * (TILE + 34)
        sheet.paste(picture, (x, y))
        name = _fitted(draw, name, small, TILE)
        draw.text((x + (TILE - draw.textlength(name, font=small)) / 2, y + TILE + 5), name, font=small,
                  fill=(230, 234, 240))
    return sheet


def texts(name, author, pack_version, folder, count, minis, version):
    """(German, English) instructions, with Windows line ends."""
    roots = [f'cpk.root = ".\\livecpk\\{folder}"'] + ([f'cpk.root = ".\\livecpk\\{folder}\\Minifaces"'] if minis else [])
    out = []
    for text, by, number in ((GERMAN, 'Von', 'Version'), (ENGLISH, 'By', 'Version')):
        about = '   '.join(part for part in (author and f'{by}: {author}', pack_version and f'{number}: {pack_version}')
                           if part)
        filled = text.format(name=name, line='=' * len(name), about=about, count=count, minis=minis, folder=folder,
                             roots='\n'.join(roots), version=version)
        out.append(filled.replace(f'{"=" * len(name)}\n\n', f'{"=" * len(name)}\n').replace('\n', '\r\n'))
    return out


def create(rows, destination, name, author='', pack_version='', version='', team_of=lambda pid: '',
           progress=lambda done, total: None):
    """Write the pack to `destination` (a .zip) and its picture next to it.  rows: id, out, name.
    Returns {'zip', 'preview' (or None), 'faces', 'minifaces'}.  An existing ZIP is replaced only when all is done."""
    from .squad_list import write_csv
    destination, folder = Path(destination), folder_name(name)
    rows = sorted(rows, key=lambda r: (team_of(r['id']).casefold(), (r.get('name') or '').casefold(), int(r['id'])))
    if len({row['id'] for row in rows}) != len(rows) or not rows:
        raise ValueError('no faces, or one ID twice')
    files = {row['id']: face_files(row) for row in rows}
    for row in rows:
        if '#Win/face.fpk' not in (inner for _, inner in files[row['id']]):
            raise FileNotFoundError(os.path.join(row['out'], row['id'], '#Win', 'face.fpk'))
    minis = {row['id']: path for row in rows for path in [miniface_path(row['out'], row['id'])] if path.is_file()}
    teams = list(dict.fromkeys(team for team in (team_of(row['id']) for row in rows) if team))
    subtitle = '  \u00b7  '.join(part for part in (f'{len(rows)} Faces', teams[0] if len(teams) == 1 else '',
                                                   author, pack_version and 'v' + pack_version.lstrip('vV')) if part)
    picture = overview(rows, name, subtitle)
    with tempfile.NamedTemporaryFile(dir=destination.parent, suffix='.zip', delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with tempfile.TemporaryDirectory(prefix='faceforge-pack-') as scratch, \
                ZipFile(temporary, 'w', compression=ZIP_DEFLATED) as archive:
            for done, row in enumerate(rows, 1):
                for path, inner in files[row['id']]:
                    archive.write(path, f"{folder}/{FACES}/{row['id']}/{inner}")
                if row['id'] in minis:
                    archive.write(minis[row['id']], f"{folder}/{MINIFACES}/{row['id']}.dds")
                progress(done, len(rows))
            german, english = texts(name, author, pack_version, folder, len(rows), len(minis), version)
            archive.writestr('LIESMICH.txt', german.encode('utf-8-sig'))
            archive.writestr('README.txt', english.encode('utf-8-sig'))
            table = os.path.join(scratch, 'players.csv')
            write_csv(table, [{'id': row['id'], 'name': row.get('name') or '', 'team': team_of(row['id']), 'rating': None}
                              for row in rows])
            archive.write(table, 'players.csv')
            if picture is not None:
                data = io.BytesIO()
                picture.save(data, 'PNG')
                archive.writestr('preview.png', data.getvalue())
        with ZipFile(temporary) as archive:
            broken = archive.testzip()
        if broken:
            raise OSError('ZIP check failed: ' + broken)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    preview = None
    if picture is not None:
        preview = destination.with_name(destination.stem + '-preview.png')
        picture.save(preview, 'PNG')
    return {'zip': str(destination), 'preview': None if preview is None else str(preview), 'faces': len(rows),
            'minifaces': len(minis)}
