"""Shut the PC down after a build, with a countdown the user can cancel."""
import subprocess
import tkinter as tk
from tkinter import ttk

SECONDS = 60
# /t 0 and no /f: with a delay Windows would force programs closed and unsaved work would be lost
COMMAND = ['shutdown', '/s', '/t', '0']


class Countdown(tk.Toplevel):
    def __init__(self, app, seconds=SECONDS):
        super().__init__(app.root)
        self.app, self.left = app, seconds
        self.title(app.t('shutdown_after'))
        self.resizable(False, False)
        self.attributes('-topmost', True)
        self.label = ttk.Label(self, padding=18, wraplength=420)
        self.label.pack()
        ttk.Button(self, text=app.t('shutdown_cancel'), command=self.cancel).pack(pady=(0, 14))
        self.protocol('WM_DELETE_WINDOW', self.cancel)
        self.bind('<Escape>', lambda _event: self.cancel())
        self.focus_force()
        self.tick()

    def tick(self):
        if self.left <= 0:
            self.destroy()
            try:
                subprocess.Popen(COMMAND, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            except OSError as error:
                self.app.log(str(error))
            return
        self.label.configure(text=self.app.t('shutdown_count', n=self.left))
        self.left -= 1
        self.timer = self.after(1000, self.tick)

    def cancel(self):
        self.after_cancel(self.timer)
        self.destroy()
