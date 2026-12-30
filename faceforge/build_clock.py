"""Remaining time of a face build from how long each step took in earlier builds on this computer.

The steps of a build are very unequal (finding a hairstyle with previews takes minutes, writing files seconds), so
counting steps is wrong.  For every kind of build the time at which each step began and the whole duration are kept."""
import json
import os
import time
from pathlib import Path

# seconds measured once; replaced by the own times after the first build of a kind
DEFAULTS = {
    'plain': ({1: 0, 2: 1, 5: 4, 6: 8, 7: 8, 8: 12}, 13),
    'hair': ({1: 0, 2: 1, 3: 5, 4: 6, 5: 7, 6: 13, 7: 14, 8: 19}, 21),
    'hair+render': ({1: 0, 2: 1, 3: 4, 4: 111, 5: 112, 6: 118, 7: 118, 8: 122}, 124),
}


def kind(cmd):
    """What decides the duration of a build command; None for other jobs."""
    args = [str(arg) for arg in cmd]
    if not any(arg.endswith('photo2face.py') for arg in args):
        return None
    name = 'hair' if '--hair' in args else 'plain'
    for flag, part in (('--render-hair', 'render'), ('--render-result', 'result'), ('--best-of', 'best'), ('--refine', 'refine'),
                       ('--flame', 'flame')):
        if flag in args:
            name += '+' + part
    return name


class BuildClock:
    def __init__(self, path, clock=time.monotonic):
        self.path, self.clock = Path(path), clock
        try:
            self.times = json.loads(self.path.read_text('utf-8'))
            assert isinstance(self.times, dict)
        except (OSError, ValueError, AssertionError):
            self.times = {}
        self.name = None

    def _known(self):
        entry = self.times.get(self.name)
        try:
            return {int(k): float(v) for k, v in entry['at'].items()}, float(entry['total'])
        except (TypeError, KeyError, ValueError, AttributeError):
            pass
        best = DEFAULTS.get(self.name) or DEFAULTS.get('+'.join((self.name or '').split('+')[:2])) \
            or DEFAULTS.get((self.name or '').split('+')[0])
        return best if best else ({}, 0.0)

    def face(self, name, workers):
        """Seconds one face of this kind takes when `workers` are built side by side; 0 = unknown."""
        for key in ('face:%s:%d' % (name, workers), name):
            try:
                return float(self.times[key]['total'])
            except (TypeError, KeyError, ValueError):
                pass
        previous, self.name = self.name, name
        total = self._known()[1]
        self.name = previous
        return total

    def learn(self, name, workers, seconds):
        """Remember how long a face of this run took (half old, half new)."""
        key = 'face:%s:%d' % (name, workers)
        before = (self.times.get(key) or {}).get('total')
        self.times[key] = {'total': seconds if before is None else (before + seconds) / 2}
        self._save()

    def _save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix('.tmp')
            temporary.write_text(json.dumps(self.times), 'utf-8')
            os.replace(temporary, self.path)
        except OSError:
            pass

    def start(self, cmd):
        self.name, self.started = kind(cmd), self.clock()
        self.seen, self.usable = {}, True

    def spoil(self):
        """Something one-off happens in this build (the face index is built): do not learn from it."""
        self.usable = False

    def total(self):
        return self._known()[1] if self.name else 0.0

    def step(self, number):
        """(share of the build done, seconds left in it) when step `number` begins; None when unknown."""
        if not self.name:
            return None
        at, total = self._known()
        if total <= 0:
            return None
        elapsed = self.clock() - self.started
        repeated = number in self.seen
        self.seen.setdefault(number, elapsed)
        if number <= 0:
            return 0.0, total
        if repeated or number not in at:
            return min(0.99, elapsed / total), max(0.0, total - elapsed)
        expected = at[number]
        # a slower or faster run than usual shows after a few seconds
        speed = min(1.6, max(0.6, elapsed / expected)) if expected > 5 else 1.0
        return min(0.99, expected / total), max(0.0, total - expected) * speed

    def finish(self):
        """The build succeeded: remember its times (half old, half new)."""
        if not self.name or not self.usable:
            return
        total = self.clock() - self.started
        old = self.times.get(self.name) or {}
        mix = lambda before, now: now if before is None else (before + now) / 2
        at = {str(k): mix((old.get('at') or {}).get(str(k)), v) for k, v in self.seen.items() if k > 0}
        self.times[self.name] = {'at': at, 'total': mix(old.get('total'), total)}
        self.name = None
        self._save()


class RunClock:
    """Remaining time of a whole run from the time whole faces take: the steps inside a face are too unequal, and
    with several faces side by side they say little.  The faces finished in this run count, before the first one
    what was learned earlier."""

    def __init__(self, name, faces, workers, expected, clock=time.monotonic):
        self.name, self.faces, self.workers, self.expected, self.clock = name, faces, workers, expected, clock
        self.running, self.spoiled, self.seconds, self.started = {}, set(), [], 0

    def start(self, face):
        self.running[face] = self.clock()
        self.started += 1

    def spoil(self, face):
        """This face also builds the face index: its duration says nothing about the others."""
        self.spoiled.add(face)

    def finish(self, face, success):
        began = self.running.pop(face, None)
        if success and began is not None and face not in self.spoiled:
            self.seconds.append(self.clock() - began)

    def mean(self):
        return sum(self.seconds) / len(self.seconds) if self.seconds else 0.0

    def remaining(self):
        """Seconds until the last face is done; None when nothing is known."""
        usual = self.mean() or self.expected
        if usual <= 0:
            return None
        now = self.clock()
        busy = [max(usual - (now - began), usual / 10) for began in list(self.running.values())]
        busy += [0.0] * max(0, self.workers - len(busy))
        for _ in range(self.faces - self.started):          # each waiting face takes the next free place
            first = busy.index(min(busy))
            busy[first] += usual
        return max(busy)
