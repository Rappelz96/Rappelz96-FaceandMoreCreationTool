"""Pause between two faces of a running batch: the current face is finished, the next one waits."""
import threading


class Gate:
    def __init__(self):
        self.paused = threading.Event()

    def toggle(self):
        if self.paused.is_set():
            self.paused.clear()
        else:
            self.paused.set()
        return self.paused.is_set()

    def open(self):
        self.paused.clear()

    def wait(self, stop, report=lambda: None, step=0.2):
        """Block while paused; "Stop" ends the wait as well."""
        if self.paused.is_set() and not stop.is_set():
            report()
            while self.paused.is_set() and not stop.wait(step):
                pass
