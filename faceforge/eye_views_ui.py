"""Window with the five eye views; rendering runs in a worker thread so the editor stays responsive."""
import queue
import threading
import tkinter as tk
from tkinter import ttk

from PIL import ImageTk


class EyeViewsWindow:
    SIZE = 300
    KEYS = (('front', 'eye_view_front'), ('side', 'eye_view_side'), ('angle', 'eye_view_angle'),
            ('right', 'eye_right'), ('left', 'eye_left'))

    def __init__(self, parent, translate, fpk_path, original_state, state):
        from .model_viewer import Scene          # heavy imports only when the window is opened
        self.t = translate
        self.original = original_state
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('eye_view_title'))
        self.win.transient(parent)
        self.scene = Scene(fpk_path)             # raises ValueError for unreadable models
        body = ttk.Frame(self.win, padding=8)
        body.pack(fill='both', expand=True)
        self.labels = {}
        self.photos = {}
        for column, (key, text_key) in enumerate(self.KEYS):
            cell = ttk.Frame(body)
            cell.grid(row=0, column=column % 3, padx=4, pady=4) if column < 3 else cell.grid(
                row=1, column=column - 3, padx=4, pady=4)
            ttk.Label(cell, text=self.t(text_key)).pack()
            label = ttk.Label(cell)
            label.pack()
            self.labels[key] = label
        ttk.Label(body, text=self.t('eye_view_legend'), wraplength=640, justify='left',
                  foreground='#888888').grid(row=1, column=2, sticky='nw', padx=8)
        self.jobs = queue.Queue()
        self.latest = None
        self.pending = None
        self.worker = threading.Thread(target=self._work, daemon=True)
        self.alive = True
        self.worker.start()
        self.win.protocol('WM_DELETE_WINDOW', self.close)
        self.update(state)
        self.win.after(100, self._poll)
        from .window_memory import remember
        remember(self.win, 'eye_views')

    def update(self, state):
        self.latest = state
        self.jobs.put(state)

    def _work(self):
        from .eye_views import render_views
        while self.alive:
            try:
                state = self.jobs.get(timeout=0.3)
            except queue.Empty:
                continue
            while not self.jobs.empty():          # skip outdated states, render only the newest
                state = self.jobs.get_nowait()
            try:
                self.pending = ('ok', render_views(self.scene, self.original, state, self.SIZE))
            except Exception as error:            # shown in the window, not swallowed
                self.pending = ('error', str(error))

    def _poll(self):
        if not self.alive:
            return
        result, self.pending = self.pending, None
        if result:
            kind, data = result
            if kind == 'ok':
                for key, image in data.items():
                    self.photos[key] = ImageTk.PhotoImage(image, master=self.win)
                    self.labels[key].configure(image=self.photos[key], text='')
            else:
                for label in self.labels.values():
                    label.configure(image='', text=self.t('eye_view_error', error=data))
        self.win.after(150, self._poll)

    def close(self):
        self.alive = False
        self.win.destroy()
