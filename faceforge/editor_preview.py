"""Display cached front renders with one shared viewport for both images."""
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk


def viewport(image_size, pane_size, zoom=None, pan=(0, 0)):
    iw, ih = image_size
    pw, ph = pane_size
    fit = min(pw / iw, ph / ih)
    scale = fit if zoom is None else zoom
    return scale, (pw - iw * scale) / 2 + pan[0] * scale, (ph - ih * scale) / 2 + pan[1] * scale


def paint_region(pane, image, scale, x, y, clip=None):
    """Sample only the visible area, even at high magnification."""
    lower, upper = clip or (0, pane.width)
    left, top = max(lower, round(x)), max(0, round(y))
    right = min(upper, round(x + image.width * scale))
    bottom = min(pane.height, round(y + image.height * scale))
    if left < right and top < bottom:
        scaled = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        if left == round(x) and top == round(y) and (right - left, bottom - top) == scaled:
            tile = image if image.size == scaled else image.resize(scaled, Image.Resampling.LANCZOS)
        else:
            source = ((left - x) / scale, (top - y) / scale,
                      (right - x) / scale, (bottom - y) / scale)
            tile = image.transform((right - left, bottom - top), Image.Transform.EXTENT,
                                   source, Image.Resampling.BICUBIC)
        pane.paste(tile, (left, top))


def compose(original, edited, size, mode, zoom, pan, divider, bg):
    width, height = size
    middle = width // 2
    pane_width = middle if mode == 'side' else width
    pane = Image.new('RGB', size, bg)
    scale, x, y = viewport(edited.size, (pane_width, height), zoom, pan)
    if mode == 'side':
        paint_region(pane, original, scale, x, y, (0, middle))
        paint_region(pane, edited, scale, x + middle, y, (middle, width))
    elif mode == 'split':
        edge = round(width * divider)
        paint_region(pane, original, scale, x, y, (0, edge))
        paint_region(pane, edited, scale, x, y, (edge, width))
    else:
        paint_region(pane, edited, scale, x, y)
    return pane


class EditorPreview(ttk.Frame):
    def __init__(self, parent, translate, background, accent):
        super().__init__(parent)
        self.t, self.background, self.accent = translate, background, accent
        self.original = self.edited = self.photo = None
        self.zoom = None
        self.pan = (0, 0)
        self.divider = .5
        self.drag = None
        self.changed = lambda: None
        self.pending = None
        self.note = self.t('no_preview')
        self.canvas = tk.Canvas(self, width=1, height=1, highlightthickness=0, bg=background)
        self.canvas.pack(fill='both', expand=True)
        toolbar = ttk.Frame(self, padding=(6, 4), style='Toolbar.TFrame')
        toolbar.pack(fill='x')
        for label, command in (('−', lambda: self.change_zoom(1 / 1.25)),
                               ('+', lambda: self.change_zoom(1.25)),
                               (self.t('ed_fit'), lambda: self.set_zoom(None)),
                               ('100 %', lambda: self.set_zoom(1.0))):
            ttk.Button(toolbar, text=label, command=command, width=max(4, len(label) + 1)).pack(side='left')
        modes = ttk.Frame(self)
        modes.pack(fill='x')
        self.mode = tk.StringVar(value='off')
        self.choices = []
        for mode, key in (('off', 'preview'), ('side', 'ed_compare'), ('split', 'ed_split')):
            button = ttk.Radiobutton(modes, variable=self.mode, value=mode, text=self.t(key),
                                     command=self.view_changed)
            button.pack(side='left', padx=5, pady=3)
            if mode != 'off':
                self.choices.append(button)
        legend = ttk.Frame(self)
        legend.pack(fill='x')
        self.before = ttk.Label(legend, text=self.t('ed_before'))
        self.before.pack(side='left', expand=True)
        self.after_label = ttk.Label(legend, text=self.t('ed_after'))
        self.after_label.pack(side='right', expand=True)
        self.canvas.bind('<Configure>', self.schedule)
        self.canvas.bind('<MouseWheel>', self.wheel)
        self.canvas.bind('<ButtonPress-1>', self.press)
        self.canvas.bind('<B1-Motion>', self.move)
        self.canvas.bind('<Left>', lambda e: self.shift(24, 0))
        self.canvas.bind('<Right>', lambda e: self.shift(-24, 0))
        self.canvas.bind('<Up>', lambda e: self.shift(0, 24))
        self.canvas.bind('<Down>', lambda e: self.shift(0, -24))
        self.canvas.configure(takefocus=True, cursor='fleur')
        self.schedule()

    def set_images(self, edited, original=None):
        self.edited, self.original = edited, original
        self.schedule()

    def destroy(self):
        if self.pending is not None:
            self.after_cancel(self.pending)
        super().destroy()

    def schedule(self, *_):
        if self.pending is None:
            self.pending = self.after_idle(self.redraw)

    def view_changed(self):
        self.schedule()
        self.changed()

    def geometry_for_image(self):
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        if self.mode.get() == 'side' and self.original:
            width //= 2
        return viewport(self.edited.size, (max(1, width), max(1, height)), self.zoom, self.pan)

    def set_zoom(self, value):
        self.zoom, self.pan = value, (0, 0)
        self.view_changed()

    def change_zoom(self, factor):
        if self.edited:
            scale, _, _ = self.geometry_for_image()
            self.zoom = max(.05, min(8.0, scale * factor))
            self.view_changed()

    def wheel(self, event):
        if event.delta:
            self.change_zoom(1.25 if event.delta > 0 else 1 / 1.25)
        return 'break'

    def press(self, event):
        self.canvas.focus_set()
        self.drag = event.x, event.y
        self.drag_divider = (self.original and self.mode.get() == 'split'
                             and abs(event.x - self.canvas.winfo_width() * self.divider) <= 12)

    def move(self, event):
        if not self.edited or self.drag is None:
            return
        if self.drag_divider:
            self.divider = max(.02, min(.98, event.x / self.canvas.winfo_width()))
            self.view_changed()
        else:
            self.shift(event.x - self.drag[0], event.y - self.drag[1])
        self.drag = event.x, event.y

    def shift(self, dx, dy):
        if self.edited:
            scale, _, _ = self.geometry_for_image()
            x, y = self.pan
            self.pan = (x + dx / scale, y + dy / scale)
            self.view_changed()
        return 'break'

    def redraw(self):
        self.pending = None
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.canvas.delete('all')
        mode = self.mode.get() if self.original else 'off'
        for button in self.choices:
            button.state(['!disabled' if self.original else 'disabled'])
        for label in (self.before, self.after_label):
            label.state(['!disabled' if mode != 'off' else 'disabled'])
        if not self.edited or width < 2 or height < 2:
            self.canvas.create_text(width // 2, height // 2, text=self.note, fill=self.accent)
            return
        image = compose(self.original, self.edited, (width, height), mode, self.zoom, self.pan,
                        self.divider, self.background)
        self.photo = ImageTk.PhotoImage(image, master=self.canvas)
        self.canvas.create_image(0, 0, image=self.photo, anchor='nw')
        if mode in ('side', 'split'):
            x = width // 2 if mode == 'side' else round(width * self.divider)
            self.canvas.create_line(x, 0, x, height, fill=self.accent, width=2)
            if mode == 'split':
                self.canvas.create_oval(x - 10, height // 2 - 12, x + 10, height // 2 + 12,
                                        fill=self.accent, outline='white', width=1)
            self.canvas.create_line(x - 3, height // 2 - 3, x - 3, height // 2 + 3, fill='white', width=1)
            self.canvas.create_line(x + 3, height // 2 - 3, x + 3, height // 2 + 3, fill='white', width=1)
