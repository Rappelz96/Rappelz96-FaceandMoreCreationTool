"""Player list from a PES 2021 Player.bin (player IDs and names).

The file is either plain or packed: an 8-byte "\\0\\1\\1WESYS" mark, two
32-bit sizes, then zlib data.  Each player is a 312-byte record with the ID
as 32-bit number at offset 8 and the name (UTF-8, zero-padded) at offset 68.
"""
import re
import struct
import unicodedata
import zlib

RECORD = 312
ID_AT, NAME_AT, NAME_LEN = 8, 68, 46


def read_player_bin(path):
    """{id: name} of all players in the file."""
    with open(path, 'rb') as f:
        d = f.read()
    if b'WESYS' in d[:8]:
        d = zlib.decompress(d[16:])
    if len(d) % RECORD:
        raise ValueError('keine Player.bin (Größe passt nicht zu 312-Byte-Einträgen)')
    out = {}
    for i in range(0, len(d), RECORD):
        pid = struct.unpack_from('<I', d, i + ID_AT)[0]
        name = d[i + NAME_AT:i + NAME_AT + NAME_LEN].split(b'\0')[0].decode('utf-8', 'replace').strip()
        if pid and name:
            out[pid] = name
    return out


def words(s):
    """Name split into plain lower-case words (no accents)."""
    s = s.replace('ı', 'i').replace('ø', 'o').replace('ß', 'ss').replace('-', ' ').replace('.', ' ')
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9 ]', '', s).split()


def search(players, text, limit=50):
    """[(id, name)] whose name contains all words of text (or whose ID starts
    with text), best first: exact name, then all words, sorted by name."""
    text = text.strip()
    if not text:
        return []
    if text.isdigit():
        hits = [(p, n) for p, n in players.items() if str(p).startswith(text)]
        return sorted(hits)[:limit]
    want = words(text)
    exact, part = [], []
    for p, n in players.items():
        w = words(n)
        if w == want:
            exact.append((p, n))
        elif all(any(x.startswith(y) for x in w) for y in want):
            part.append((p, n))
    return (sorted(exact, key=lambda t: t[1]) + sorted(part, key=lambda t: t[1]))[:limit]


def from_filename(fname):
    """(name, id) guessed from a photo file name such as '91048.png',
    '91048_Meiser.png' or 'Meiser - 91048.jpg'; missing parts are ''."""
    import os
    base = os.path.splitext(os.path.basename(fname))[0].strip()
    m = re.match(r'^(\d{3,})[\s_\-.]+(.+)$', base)
    if m:
        return m.group(2).replace('_', ' ').strip(), m.group(1)
    m = re.match(r'^(.+?)[\s_\-.]+(\d{3,})$', base)
    if m:
        return m.group(1).replace('_', ' ').strip(), m.group(2)
    if base.isdigit():
        return '', base
    return base.replace('_', ' ').strip(), ''
