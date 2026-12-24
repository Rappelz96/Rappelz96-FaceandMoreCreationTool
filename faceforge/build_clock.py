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
    for flag, part in (('--render-hair', 'render'), ('--render-result', 'result'), ('--best-of', 'best'),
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
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix('.tmp')
            temporary.write_text(json.dumps(self.times), 'utf-8')
            os.replace(temporary, self.path)
        except OSError:
            pass
