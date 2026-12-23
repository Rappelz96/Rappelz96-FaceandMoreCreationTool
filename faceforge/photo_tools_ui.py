"""Window "Photo tools": edit a photo by hand and correct eyes and mouth; saves a copy."""
import threading
import tkinter as tk
from dataclasses import replace
from tkinter import messagebox, ttk

import numpy as np
from PIL import Image, ImageTk

from . import photo_points
from .photo_tools import Edit, apply, destination, load

PREVIEW = 1000          # longest side of the working copy; the saved picture keeps the full resolution
DOTS = ('#39d0ff', '#39d0ff', '#ff6fa5', '#ff6fa5')
SEARCH = threading.Lock()


class PhotoToolsDialog:
    def __init__(self, app, source, saved):
        self.app, self.t, self.source, self.saved = app, app.t, source, saved
        self.full = load(source)
        self.small = self.full.copy()
        self.small.thumbnail((PREVIEW, PREVIEW), Image.Resampling.LANCZOS)
        self.edit = Edit()
        self.found = None               # detected anchors, shares of the edited picture
        self.moves = np.zeros((4, 2))
        self.drag = None
        self.box = (0, 0, 1, 1)         # where the picture is on the canvas
        self.shown = None               # (edit, canvas width, height) of that picture
        self.waiting = None             # a face search that is about to start
        self.win = tk.Toplevel(app.root)
        self.win.title(self.t('pt_title'))
        self.win.transient(app.root)
        from .ui_style import apply_window_size
        apply_window_size(self.win, '1100x760', center=True)

        side = ttk.Frame(self.win, padding=12)
        side.pack(side='right', fill='y')
        turn = ttk.Frame(side)
        turn.pack(fill='x')
        ttk.Button(turn, text='\u21ba 90\u00b0', command=lambda: self.turn(-1)).pack(side='left', expand=True, fill='x')
        ttk.Button(turn, text='\u21bb 90\u00b0', command=lambda: self.turn(1)).pack(side='left', expand=True, fill='x')
        ttk.Button(side, text=self.t('pt_mirror'), command=self.mirror).pack(fill='x', pady=4)
        self.values = {}
        for name, label, low, high, start in (('angle', 'pt_angle', -30, 30, 0),
                                              ('brightness', 'pt_bright', 0.5, 1.5, 1),
                                              ('contrast', 'pt_contrast', 0.5, 1.5, 1),
                                              ('sharpness', 'pt_sharp', 0, 3, 1)):
            ttk.Label(side, text=self.t(label)).pack(anchor='w', pady=(8, 0))
            value = self.values[name] = tk.DoubleVar(self.win, start)
            ttk.Scale(side, from_=low, to=high, variable=value, length=220,
                      command=lambda _=None, n=name: self.slide(n)).pack(fill='x')
        self.cropping = tk.BooleanVar(self.win, False)
        self.pointing = tk.BooleanVar(self.win, False)
        ttk.Checkbutton(side, text=self.t('pt_crop'), variable=self.cropping,
                        command=self.toggle_crop).pack(anchor='w', pady=(12, 0))
        ttk.Checkbutton(side, text=self.t('pt_points'), variable=self.pointing,
                        command=self.toggle_points).pack(anchor='w')
        self.status = ttk.Label(side, text=self.t('pt_hint'), style='Hint.TLabel', wraplength=230, justify='left')
        self.status.pack(anchor='w', pady=8)
        ttk.Button(side, text=self.t('cancel'), command=self.win.destroy).pack(side='bottom', fill='x')
        ttk.Button(side, text=self.t('pt_save'), style='Accent.TButton',
                   command=self.save).pack(side='bottom', fill='x', pady=4)
        ttk.Button(side, text=self.t('reset'), command=self.reset).pack(side='bottom', fill='x')

        self.canvas = tk.Canvas(self.win, bg='#262a30', highlightthickness=0)
        self.canvas.pack(side='left', fill='both', expand=True)
        self.canvas.bind('<Configure>', lambda _: self.draw())
        self.canvas.bind('<ButtonPress-1>', self.press)
        self.canvas.bind('<B1-Motion>', self.motion)
        self.canvas.bind('<ButtonRelease-1>', self.release)
        self.win.bind('<Escape>', lambda _: self.win.destroy())

    # ------------------------------------------------------------ changes
    def change(self, **values):
        """A change of the geometry moves the face: detected points are read again."""
        geometry = any(key in values for key in ('quarters', 'mirror', 'angle', 'crop'))
        self.edit = replace(self.edit, **values)
        if geometry:
            self.found, self.moves = None, np.zeros((4, 2))
        self.draw()
        if geometry and self.pointing.get():
            self.later()

    def later(self):
        """One search when a slider has come to rest, not one for every step of it."""
        if self.waiting is not None:
            self.win.after_cancel(self.waiting)
        self.waiting = self.win.after(300, self.detect)

    def geometry(self):
        return self.edit.quarters, self.edit.mirror, self.edit.angle, self.edit.crop

    def turn(self, step):
        self.change(quarters=(self.edit.quarters + step) % 4, crop=None)

    def mirror(self):
        self.change(mirror=not self.edit.mirror, crop=None)

    def slide(self, name):
        self.change(**{name: round(self.values[name].get(), 2)})

    def reset(self):
        for name, value in self.values.items():
            value.set(0 if name == 'angle' else 1)
        self.cropping.set(False)
        self.pointing.set(False)
        self.edit, self.found, self.moves = Edit(), None, np.zeros((4, 2))
        self.draw()

    def toggle_crop(self):
        if self.cropping.get():         # choose on the whole picture
            self.pointing.set(False)
            self.change(crop=None)
        else:
            self.draw()

    def toggle_points(self):
        if self.pointing.get():
            self.cropping.set(False)
            if self.found is None:
                self.detect()
        self.draw()

    def detect(self):
        self.waiting = None
        where = self.geometry()
        picture = np.asarray(apply(self.small, self.edit).convert('RGB'))
        self.status.configure(text=self.t('pt_search'))

        def work():
            try:
                from . import landmarks
                with SEARCH:                        # one detector, one search at a time
                    points = landmarks.detect(picture)
                shares = None if points is None else photo_points.anchors(points) / picture.shape[1::-1]
            except Exception:  # noqa: BLE001 - shown as "no face found"
                shares = None
            self.win.after(0, lambda: self.detected(where, shares))
        threading.Thread(target=work, daemon=True).start()

    def detected(self, where, shares):
        if not self.win.winfo_exists() or where != self.geometry():     # tone changes keep the result
            return
        self.found = shares
        self.status.configure(text=self.t('pt_hint' if shares is not None else 'pt_noface'))
        self.draw()

    # ------------------------------------------------------------ picture and mouse
    def draw(self):
        width, height = max(self.canvas.winfo_width(), 50), max(self.canvas.winfo_height(), 50)
        if self.shown != (self.edit, width, height):      # dragging a point must not work on the picture again
            picture = apply(self.small, self.edit)
            scale = min(width / picture.width, height / picture.height)
            size = (max(1, int(picture.width * scale)), max(1, int(picture.height * scale)))
            picture = picture.resize(size, Image.Resampling.BILINEAR)
            self.box = ((width - size[0]) // 2, (height - size[1]) // 2, size[0], size[1])
            self.image = ImageTk.PhotoImage(picture, master=self.win)
            self.shown = (self.edit, width, height)
        self.canvas.delete('all')
        self.canvas.create_image(self.box[0], self.box[1], anchor='nw', image=self.image)
        if self.pointing.get() and self.found is not None:
            for colour, (x, y) in zip(DOTS, self.screen(self.found + self.moves)):
                self.canvas.create_oval(x - 6, y - 6, x + 6, y + 6, outline=colour, width=2)
                self.canvas.create_line(x - 2, y, x + 3, y, fill=colour)
                self.canvas.create_line(x, y - 2, x, y + 3, fill=colour)

    def screen(self, shares):
        x, y, w, h = self.box
        return np.asarray(shares) * (w, h) + (x, y)

    def share(self, event):
        x, y, w, h = self.box
        return np.clip(((event.x - x) / w, (event.y - y) / h), 0.0, 1.0)

    def press(self, event):
        self.drag = None
        if self.cropping.get():
            self.drag = ('crop', self.share(event))
        elif self.pointing.get() and self.found is not None:
            distance = np.linalg.norm(self.screen(self.found + self.moves) - (event.x, event.y), axis=1)
            if distance.min() <= 16:
                self.drag = ('point', int(distance.argmin()))

    def motion(self, event):
        if self.drag is None:
            return
        kind, value = self.drag
        if kind == 'point':
            self.moves[value] = self.share(event) - self.found[value]
            self.draw()
        else:
            self.canvas.delete('crop')
            (x0, y0), (x1, y1) = self.screen(value), self.screen(self.share(event))
            self.canvas.create_rectangle(x0, y0, x1, y1, outline='#ffffff', dash=(4, 3), width=2, tags='crop')

    def release(self, event):
        if self.drag and self.drag[0] == 'crop':
            end, start = self.share(event), self.drag[1]
            low, high = np.minimum(start, end), np.maximum(start, end)
            if (high - low).min() > 0.05:
                self.cropping.set(False)
                self.change(crop=(float(low[0]), float(low[1]), float(high[0]), float(high[1])))
            else:
                self.draw()
        self.drag = None

    # ------------------------------------------------------------ save
    def save(self):
        try:
            picture = apply(self.full, self.edit)
            path = destination(self.app.cfg['out'], self.source)
            picture.save(path)
            if self.found is not None and np.abs(self.moves).max() > 1e-4:
                from . import landmarks
                points = landmarks.detect(np.asarray(picture.convert('RGB')))
                if points is None:
                    messagebox.showwarning(self.t('pt_title'), self.t('pt_noface'), parent=self.win)
                else:
                    size = np.array(picture.size, np.float64)
                    photo_points.save(path, picture.size, photo_points.anchors(points), self.moves * size)
        except (OSError, ValueError) as error:
            messagebox.showerror(self.t('pt_title'), str(error), parent=self.win)
            return
        self.win.destroy()
        self.saved(path)
