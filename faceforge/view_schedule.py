"""When and how large the 3D view is drawn: the size follows how fast this PC really is (measured, not guessed)."""
import math

CARD_DRAG = {'fast': 640, 'balanced': 896, 'best': 1024}    # largest picture while turning, graphics card
CPU_DRAG_TARGET = 0.09      # seconds one picture should take while turning without a graphics card
CPU_DRAG_MIN = 160
SHARP_LIMIT = 0.6           # a sharper resting picture is only drawn when it is expected to take less than this
TURN_SPEED = 90.0           # turntable, degrees per second
TURN_INTERVAL = 0.04        # turntable: at most 25 pictures per second
WHEEL_HOLD = 0.25           # a wheel notch counts as interaction for this long


class ViewSchedule:
    def __init__(self):
        self.cost = {}                  # (card, draft) -> seconds per pixel, smoothed

    def measured(self, card, draft, size, seconds):
        if size <= 0 or seconds <= 0:
            return
        new = seconds / (size * size)
        old = self.cost.get((card, draft))
        self.cost[(card, draft)] = new if old is None else 0.5 * old + 0.5 * new

    def estimate(self, card, draft, size):
        cost = self.cost.get((card, draft), self.cost.get((card, not draft)))
        return None if cost is None else cost * size * size

    def drag_size(self, shown, card, quality, profile_size):
        if card:
            return max(128, min(shown, CARD_DRAG[quality]))
        cost = self.cost.get((False, True))
        size = min(256, profile_size) if cost is None else int(math.sqrt(CPU_DRAG_TARGET / cost))
        size = size // 32 * 32                  # steps: no resizing jitter from picture to picture
        return max(128, min(shown, max(CPU_DRAG_MIN, min(profile_size, size))))

    def allows_sharp(self, card, size):
        expected = self.estimate(card, False, size)
        return card if expected is None else expected <= SHARP_LIMIT
