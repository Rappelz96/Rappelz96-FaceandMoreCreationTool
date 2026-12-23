"""Which player does a photo file belong to?

Stages, best first; the first stage with a hit decides (the number is the reliability shown to the user):

  100  player ID in the file name
  100  remembered correction of the user
   95  full name
   90  other spelling (ue for ü, words written together)
   88  first and last name swapped
   80  initial + last name, or the full name plus extra words
   65  part of the name                       -> assigned, marked "unsure" (as before 0.84)
   40  similar name (typing error)            -> never assigned, only offered

Several players at the deciding stage are never assigned blindly: they are offered as candidates.
Everything is local; corrections are stored in Data/player-matches.json.
"""
import difflib
import json
import os
import re
import unicodedata

from .players import from_filename

AUTO = 80                  # from this score on a single hit needs no check
MAX_CANDIDATES = 30
YEARS = range(1990, 2036)  # "Name_2022.jpg" is a year, not necessarily player 2022

_PLAIN = str.maketrans({'ß': 'ss', 'ø': 'o', 'ł': 'l', 'đ': 'd', 'ð': 'd', 'æ': 'ae', 'œ': 'oe', 'þ': 'th',
                        'ı': 'i', "'": None, '’': None, '`': None, '´': None})
_UMLAUT = str.maketrans({'ä': 'ae', 'ö': 'oe', 'ü': 'ue'})
# words that photo files carry besides the name; only dropped when the whole text finds nothing good
NOISE = frozenset(('face', 'faces', 'foto', 'photo', 'pic', 'picture', 'img', 'image', 'bild', 'hd', 'hq', 'uhd',
                   'final', 'copy', 'kopie', 'neu', 'new', 'edit', 'edited', 'portrait', 'front', 'frontal', 'side',
                   'seite', 'seitlich', 'profil', 'profile', 'hair', 'frisur', 'screenshot', 'whatsapp', 'png',
                   'jpg', 'jpeg', 'webp', 'pes', 'fifa'))


def fold(text, umlaut=False):
    """Plain lower-case words of a name; numbers are dropped."""
    text = unicodedata.normalize('NFC', str(text)).lower()
    if umlaut:
        text = text.translate(_UMLAUT)
    text = unicodedata.normalize('NFKD', text.translate(_PLAIN)).encode('ascii', 'ignore').decode()
    return re.findall(r'[a-z]+', text)


def _without_noise(words):
    return [w for w in words if w not in NOISE and not (len(w) == 1 and w in 'vx')]


class PlayerIndex:
    """Lookup tables over {id: name}; build once per Player.bin."""

    def __init__(self, players):
        self.players = players
        self.words = {}
        self.full, self.joined, self.swapped, self.word = {}, {}, {}, {}
        for pid, name in players.items():
            w = fold(name)
            if not w:
                continue
            self.words[pid] = w
            self.full.setdefault(' '.join(w), []).append(pid)
            self.swapped.setdefault(' '.join(sorted(w)), []).append(pid)
            for key in {''.join(w), ''.join(fold(name, umlaut=True))}:
                self.joined.setdefault(key, []).append(pid)
            for x in set(w):
                self.word.setdefault(x, []).append(pid)

    # -------------------------------------------------------------- stages
    def _strong(self, q, qu):
        """(score, [ids]) of the certain stages (80 and up) for the words q (qu: umlaut spelling), or None."""
        if not q:
            return None
        score, hit = 95, self.full.get(' '.join(q))
        if not hit:
            score, hit = 90, self.joined.get(''.join(q)) or self.joined.get(''.join(qu))
        if hit:
            if len(q) == 1:                    # "Silva" may be one player's whole name and many others' surname
                hit = list(dict.fromkeys(hit + self.word.get(q[0], [])))
            elif any(len(w) == 1 for w in q):  # "M Smith" is listed as such, but may mean Mark Smith too
                hit = list(dict.fromkeys(hit + self._initials(q)))
            return score, hit
        if len(q) < 2:
            return None
        hit = self.swapped.get(' '.join(sorted(q)))
        if hit:
            return 88, hit
        hit = self._initials(q) or self._contained(q)
        return (80, hit) if hit else None

    def _initials(self, q):
        """"L Messi" for Lionel Messi, and "Lionel Messi" for a player listed as "L. Messi"."""
        long = [w for w in q if len(w) > 1]
        if not long:
            return []
        out = []
        for pid in self.word.get(max(long, key=len), []):
            w = self.words[pid]
            if len(w) != len(q):
                continue
            rest = list(w)
            short = []
            for x in q:
                if x in rest:
                    rest.remove(x)
                else:
                    short.append(x)
            if short and len(short) < len(q) and len(short) == len(rest) and all(
                    any((len(a) == 1 and b.startswith(a)) or (len(b) == 1 and a.startswith(b)) for b in rest)
                    for a in short):
                out.append(pid)
        return out

    def _contained(self, q):
        """Players whose full name of two or more words stands unbroken inside the longer text."""
        text = ' %s ' % ' '.join(q)
        found = {}
        for x in set(q):
            for pid in self.word.get(x, []):
                w = self.words[pid]
                if 1 < len(w) < len(q) and ' %s ' % ' '.join(w) in text:
                    found[pid] = len(w)
        longest = max(found.values(), default=0)
        return [pid for pid, n in found.items() if n == longest]

    def _partial(self, q):
        """Every word of the text starts a word of the name (the search of 0.83)."""
        if not q or max(map(len, q)) < 2:
            return []
        key = max(q, key=len)
        pool = {pid for x, ids in self.word.items() if x.startswith(key) for pid in ids}
        return [pid for pid in pool if all(any(x.startswith(y) for x in self.words[pid]) for y in q)]

    def _similar(self, q):
        """Players whose name is close to the text despite typing errors, closest first."""
        if not q or max(map(len, q)) < 4:
            return []
        longest = max(q, key=len)
        pool = [x for x in self.word if abs(len(x) - len(longest)) <= 2]
        near = difflib.get_close_matches(longest, pool, n=8, cutoff=0.75)
        want = ' '.join(sorted(q))
        scored = []
        for pid in {p for x in near for p in self.word[x]}:
            w = self.words[pid]
            have = ' '.join(sorted(w)) if len(q) > 1 else max(w, key=lambda x: difflib.SequenceMatcher(
                None, x, longest).ratio())
            ratio = difflib.SequenceMatcher(None, want, have).ratio()
            if ratio >= 0.8:
                scored.append((-ratio, self.players[pid], pid))
        return [pid for _r, _n, pid in sorted(scored)]

    # -------------------------------------------------------------- result
    def _result(self, status, score=0, pid='', name='', candidates=()):
        ordered = sorted(candidates, key=lambda p: (self.players.get(p, ''), p))
        return {'status': status, 'score': score, 'id': str(pid), 'name': name or self.players.get(
            int(pid) if str(pid).isdigit() else None, ''), 'candidates': [
            (p, self.players[p]) for p in ordered[:MAX_CANDIDATES]], 'total': len(ordered)}

    def by_name(self, text):
        """Best result for a name (no ID)."""
        q, qu = fold(text), fold(text, umlaut=True)
        clean, cleanu = _without_noise(q), _without_noise(qu)
        found = self._strong(q, qu) or (self._strong(clean, cleanu) if clean != q else None)
        if not found:
            hits = self._partial(clean)
            if hits:
                found = 65, hits
        if found:
            score, hits = found
            if len(hits) > 1:
                return self._result('ambiguous', score, candidates=hits)
            return self._result('auto' if score >= AUTO else 'unsure', score, hits[0])
        hits = self._similar(clean)
        if hits:
            return self._result('ambiguous', 40, candidates=hits)
        return self._result('none')

    def match(self, path, memory=None):
        """Result for a photo file: dict(status, score, id, name, candidates, total).

        status: exact (ID), manual (remembered), auto, unsure, ambiguous, none."""
        memory = memory or {}
        name_part, pid = from_filename(path)
        stem_key, name_key = memory_keys(path)
        for table, key in (('files', stem_key), ('names', name_key)):
            known = str(memory.get(table, {}).get(key, '')) if key else ''
            # a remembered name never overrides an ID written into the file name
            if known.isdigit() and (table == 'files' or not pid):
                return self._result('manual', 100, known, self.players.get(int(known), name_part))
        if not pid:
            found = self.by_name(name_part)
            found['name'] = found['name'] or name_part
            return found
        number = int(pid)
        words = _without_noise(fold(name_part))
        if number not in self.players:
            if number in YEARS and words:
                found = self.by_name(name_part)
                if found['status'] != 'none':
                    return dict(found, status='unsure') if found['id'] else found
            return self._result('none', 0, pid, name_part)
        own = self.words.get(number, [])
        if not words or any(x.startswith(y) or (len(x) > 2 and y.startswith(x))
                            for x in own for y in words if len(y) > 1):
            return self._result('exact', 100, pid)
        other = self.by_name(name_part)
        if number in YEARS and other['total' if other['status'] == 'ambiguous' else 'score'] \
                and other['status'] != 'none':           # the number was a year: the name decides
            return dict(other, status='unsure') if other['id'] else other
        if other['id'] and other['score'] >= AUTO and other['id'] != pid:       # ID and name contradict
            return self._result('unsure', 65, pid, candidates=[number, int(other['id'])])
        return self._result('exact', 100, pid)


# ------------------------------------------------------------------ memory
def memory_keys(path):
    """(key of the whole file name, key of the name in it) - '' when too little to recognise it again."""
    stem = os.path.splitext(os.path.basename(path))[0]
    stem_key = ' '.join(re.findall(r'[a-z0-9]+', unicodedata.normalize('NFC', stem).lower().replace('_', ' ')))
    words = _without_noise(fold(from_filename(path)[0]))
    name_key = ' '.join(sorted(words)) if any(len(w) >= 3 for w in words) else ''
    return stem_key, name_key


def load_memory(path):
    """{'files': {...}, 'names': {...}}; a missing or damaged file gives empty tables."""
    try:
        with open(path, encoding='utf-8') as stream:
            data = json.load(stream)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    return {table: dict(data[table]) if isinstance(data.get(table), dict) else {} for table in ('files', 'names')}


def remember(path, photo, pid):
    """Store the user's choice for this file name; returns the new memory."""
    memory = load_memory(path)
    if os.path.exists(path) and not any(memory.values()):
        with open(path, 'rb') as stream:                 # keep a damaged or foreign file before writing
            old = stream.read()
        if old.strip() and b'"files"' not in old:
            os.replace(path, path + '.bak')
    stem_key, name_key = memory_keys(photo)
    for table, key in (('files', stem_key), ('names', name_key)):
        if key:
            memory[table][key] = str(pid)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as stream:
        json.dump(dict(memory, version=1), stream, ensure_ascii=False, indent=1)
    os.replace(temporary, path)
    return memory
