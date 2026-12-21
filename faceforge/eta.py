"""Remaining-time estimate shared by every progress display."""
import time


def format_duration(seconds):
    """mm:ss, or h:mm:ss from one hour on."""
    seconds = max(0, int(round(seconds)))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f'{hours:d}:{minutes:02d}:{secs:02d}' if hours else f'{minutes:02d}:{secs:02d}'


class Eta:
    """Estimate the remaining time from a progress fraction.

    ``update(done, total)`` takes any monotone progress (items, steps or a
    fraction). The estimate is smoothed so the label does not jump, and it
    stays empty until enough has happened to be meaningful.
    """

    MIN_SECONDS = 3.0        # too little data before this
    MIN_FRACTION = 0.01
    SMOOTHING = 0.3

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.reset()

    def reset(self):
        self.base = None         # (fraction, time) of the first update
        self.smoothed = None
        self.stamp = None

    def update(self, done, total):
        """Record progress; returns the remaining seconds or None."""
        if total <= 0:
            return None
        fraction = min(1.0, max(0.0, done / total))
        now = self.clock()
        if self.base is None:
            # The speed is measured from the first update on, so a run that
            # resumes at 60 % (saved hairstyle index) is not read as "60 % in
            # a moment".
            self.base = (fraction, now)
        if fraction >= 1.0:
            self.smoothed, self.stamp = 0.0, now
            return 0.0
        elapsed = now - self.base[1]
        gained = fraction - self.base[0]
        if gained < self.MIN_FRACTION or elapsed < self.MIN_SECONDS:
            return None
        raw = elapsed * (1.0 - fraction) / gained
        current = self.remaining(now)
        self.smoothed = raw if current is None else current + self.SMOOTHING * (raw - current)
        self.stamp = now
        return self.smoothed

    def remaining(self, now=None):
        """Seconds left, counting down between updates; None if unknown."""
        if self.smoothed is None:
            return None
        now = self.clock() if now is None else now
        return max(0.0, self.smoothed - (now - self.stamp))

    def text(self, template, now=None):
        """``template`` with ``{time}`` filled in, or '' while unknown."""
        left = self.remaining(now)
        return '' if left is None else template.format(time=format_duration(left))
