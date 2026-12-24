"""Layer Studio window: PNG layers (tattoos, scars) over a face texture, live preview, applied into a copy."""
import dataclasses
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from PIL import ImageTk

from . import texture_layers as tl
from . import texture_studio as ts
from . import uv_map
from .texture_studio_ui import confirm_save


class LayerStudio:
    SIZE = 512

    def __init__(self, parent, translate, face_dir, on_preview=None):
        from pesfmt.ftex import Ftex
        self.t, self.face_dir = translate, Path(face_dir)
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('lay_title'))
        self.win.transient(parent)
        self.textures = [s for s, _p in ts.list_textures(self.face_dir)]
        self.layers, self.images = [], {}
        self.history = tl.History()
        self.stem, self.kept, self.keep_job = None, [], None      # texture shown, last remembered state
        self.on_preview, self.preview_job, self.head, self.shown_live = on_preview, None, None, False
        from .ui_style import scroll_column
        side = ttk.Frame(scroll_column(self.win, side='left', fill='y'), padding=8)
        side.pack(fill='both', expand=True)
        self.texture = ttk.Combobox(side, state='readonly', values=self.textures, width=26)
        if self.textures:
            self.texture.current(self.textures.index('face_bsm_alp') if 'face_bsm_alp' in self.textures else 0)
        self.texture.pack(fill='x')
        self.texture.bind('<<ComboboxSelected>>', lambda _e: self.switch_texture())
        self.listbox = tk.Listbox(side, width=30, height=7, exportselection=False)
        self.listbox.pack(fill='x', pady=4)
        self.listbox.bind('<<ListboxSelect>>', lambda _e: self.load_controls())
        row = ttk.Frame(side)
        row.pack(fill='x')
        ttk.Button(row, text=self.t('lay_add'), command=self.add).pack(side='left', fill='x', expand=True)
        ttk.Button(row, text='Aa', width=4, command=self.add_text).pack(side='left', padx=(4, 0))
        ttk.Button(row, text=self.t('lay_remove'), command=self.remove).pack(side='left', padx=(4, 0))
        steps = ttk.Frame(side)
        steps.pack(fill='x', pady=(2, 0))
        for symbol, command in (('\u21b6', self.undo), ('\u21b7', self.redo), ('\u25b2', lambda: self.reorder(-1)),
                                ('\u25bc', lambda: self.reorder(1))):
            ttk.Button(steps, text=symbol, width=4, command=command).pack(side='left', fill='x', expand=True, padx=1)
        self.win.bind('<Control-z>', lambda _e: self.undo())
        self.win.bind('<Control-y>', lambda _e: self.redo())
        self.vars = {}
        for key, low, high in (('x', 0, 1), ('y', 0, 1), ('scale', 0.05, 8), ('rotation', -180, 180), ('opacity', 0, 1)):
            ttk.Label(side, text=self.t('lay_' + key)).pack(anchor='w', pady=(6, 0))
            var = tk.DoubleVar(value=0)
            scale = ttk.Scale(side, from_=low, to=high, variable=var, command=lambda _v: self.changed())
            scale.pack(fill='x')
            scale.bind('<ButtonRelease-1>', lambda _e: self.history.record(self.layers))
            self.vars[key] = var
        ttk.Label(side, text=self.t('lay_blend')).pack(anchor='w', pady=(6, 0))
        self.blend = ttk.Combobox(side, state='readonly', width=14, values=[self.t('lay_' + b) for b in tl.BLENDS])
        self.blend.current(0)
        self.blend.pack(anchor='w')
        self.blend.bind('<<ComboboxSelected>>', lambda _e: self.changed())
        self.enabled = tk.BooleanVar(value=True)
        ttk.Checkbutton(side, text=self.t('lay_on'), variable=self.enabled, command=self.changed).pack(anchor='w')
        guides = ttk.Frame(side)
        guides.pack(fill='x', pady=(4, 0))
        self.show_guides = tk.BooleanVar(value=True)
        self.snap_on = tk.BooleanVar(value=True)
        ttk.Checkbutton(guides, text=self.t('lay_guides'), variable=self.show_guides, command=self.refresh).pack(side='left')
        ttk.Checkbutton(guides, text=self.t('lay_snap'), variable=self.snap_on).pack(side='left', padx=(8, 0))
        grid = ttk.Frame(side)
        grid.pack(fill='x')
        ttk.Label(grid, text=self.t('lay_grid')).pack(side='left')
        self.grid_n = ttk.Combobox(grid, state='readonly', width=4, values=[str(n) for n in tl.GRID_CHOICES])
        self.grid_n.current(1)
        self.grid_n.pack(side='left', padx=4)
        self.grid_n.bind('<<ComboboxSelected>>', lambda _e: self.refresh())
        ttk.Button(grid, text=self.t('lay_mirror'), command=self.mirror).pack(side='left', fill='x', expand=True)
        row = ttk.Frame(side)
        row.pack(fill='x', pady=(8, 0))
        ttk.Button(row, text=self.t('lay_save'), command=self.save).pack(side='left', fill='x', expand=True)
        ttk.Button(row, text=self.t('lay_load'), command=self.load).pack(side='left', fill='x', expand=True, padx=(4, 0))
        ttk.Button(side, text=self.t('lay_apply'), style='Accent.TButton', command=self.apply).pack(fill='x', pady=(8, 2))
        ttk.Label(side, text=self.t('lay_note'), wraplength=230, justify='left', foreground='#888888').pack(fill='x', pady=6)
        self.show_uv = tk.BooleanVar(value=False)
        ttk.Checkbutton(guides, text='UV', variable=self.show_uv, command=self.refresh).pack(side='left', padx=(8, 0))
        self.show_alpha = tk.BooleanVar(value=False)       # off: colours as written (skin visible), on: with transparency
        ttk.Checkbutton(guides, text='\u03b1', variable=self.show_alpha, command=self.refresh).pack(side='left', padx=(8, 0))
        self.live = tk.BooleanVar(value=False)
        if on_preview:
            ttk.Checkbutton(side, text='3D live', variable=self.live, command=self.schedule_preview).pack(anchor='w')
        self.info = ttk.Label(side, text='', wraplength=230, justify='left')
        self.info.pack(fill='x')
        self.win.protocol('WM_DELETE_WINDOW', self.close)
        self.view = tk.Canvas(self.win, width=self.SIZE, height=self.SIZE, highlightthickness=0)
        self.view.pack(side='left', padx=8, pady=8)
        self.view.bind('<B1-Motion>', self.drag)
        self.view.bind('<ButtonRelease-1>', lambda _e: self.history.record(self.layers))
        self.view.bind('<Button-1>', self.drag)
        self.base = None
        self.photo = None
        self.load_base()
        self.win.geometry('+40+10')          # size follows the content, the side column scrolls
        from .window_memory import remember
        remember(self.win, 'texture_layers', size=False)

    def load_base(self):
        from pesfmt.ftex import Ftex
        if not self.textures:
            return
        stem = self.texture.get()
        ftex = Ftex.read(ts.texture_dir(self.face_dir) / (stem + '.ftex'))
        self.base_full = ftex.image().convert('RGBA')
        self.info.configure(text=uv_map.texture_info(ftex))
        self.base = self.base_full.copy()
        self.base.thumbnail((self.SIZE, self.SIZE))
        self.recall(stem)
        self.refresh()

    def switch_texture(self):
        self.keep()                                      # what was changed on the texture we leave
        self.load_base()

    def recall(self, stem):
        """Bring back the layers of this texture. Without a memory the current layers stay, as before, and are
        only remembered for this texture once they are changed."""
        self.stem, missing = stem, 0
        layers = tl.recall_layers(self.face_dir, stem)
        if layers is not None:
            found = []
            for layer in layers:
                try:
                    if layer.path not in self.images:
                        self.images[layer.path] = tl.load_png(layer.path)
                    found.append(layer)
                except Exception:  # noqa: BLE001 - the picture was moved or deleted
                    missing += 1
            self.layers, self.history = found, tl.History(found)
            self.listbox.delete(0, 'end')
            for layer in found:
                self.listbox.insert('end', Path(layer.path).name)
            if found:
                self.listbox.selection_set('end')
                self.load_controls()
        self.kept = [dataclasses.replace(layer) for layer in self.layers]
        if missing:
            self.info.configure(text=self.info.cget('text') + '\n' + self.t('lay_missing', n=missing))

    def keep(self):
        if self.keep_job:
            self.win.after_cancel(self.keep_job)
            self.keep_job = None
        if self.stem is None or self.layers == self.kept:
            return
        try:
            tl.remember_layers(self.face_dir, self.stem, self.layers)
            self.kept = [dataclasses.replace(layer) for layer in self.layers]
        except OSError as error:
            self.info.configure(text=str(error))

    def selected(self):
        sel = self.listbox.curselection()
        return self.layers[sel[0]] if sel else None

    def add_text(self):
        text = simpledialog.askstring(self.t('lay_title'), self.t('lay_text_ask'), parent=self.win)
        path = tl.text_png(text or '', tl.DATA / 'layer-text')
        if path:
            self.add(path)
            if self.layers and self.layers[-1].path == path:
                self.layers[-1].scale = 0.45            # a script is wide: start small, the slider grows it
                self.load_controls()
                self.refresh()
                self.history.record(self.layers)

    def add(self, path=None):
        path = path or filedialog.askopenfilename(parent=self.win, filetypes=[('PNG', '*.png')])
        if not path:
            return
        try:
            self.images[path] = tl.load_png(path)
        except Exception as error:
            messagebox.showerror(self.t('lay_title'), str(error), parent=self.win)
            return
        self.layers.append(tl.Layer(path))
        self.listbox.insert('end', Path(path).name)
        self.listbox.selection_clear(0, 'end')
        self.listbox.selection_set('end')
        self.load_controls()
        self.refresh()
        self.history.record(self.layers)

    def remove(self):
        sel = self.listbox.curselection()
        if sel:
            del self.layers[sel[0]]
            self.listbox.delete(sel[0])
            self.refresh()
            self.history.record(self.layers)

    def rebuild_list(self, select=None):
        self.listbox.delete(0, 'end')
        for layer in self.layers:
            self.listbox.insert('end', Path(layer.path).name)
        if select is not None and self.layers:
            self.listbox.selection_set(min(select, len(self.layers) - 1))
            self.load_controls()
        self.refresh()

    def undo(self):
        self.restore(self.history.undo())

    def redo(self):
        self.restore(self.history.redo())

    def restore(self, layers):
        sel = self.listbox.curselection()
        self.layers = layers
        for layer in layers:
            if layer.path not in self.images:
                self.images[layer.path] = tl.load_png(layer.path)
        self.rebuild_list(sel[0] if sel else 0)

    def reorder(self, direction):
        sel = self.listbox.curselection()
        if sel:
            new = tl.move(self.layers, sel[0], direction)
            self.rebuild_list(new)
            self.history.record(self.layers)

    def load_controls(self):
        layer = self.selected()
        if layer:
            for key in self.vars:
                self.vars[key].set(getattr(layer, key))
            self.blend.current(tl.BLENDS.index(layer.blend))
            self.enabled.set(layer.enabled)

    def changed(self):
        layer = self.selected()
        if layer:
            for key, var in self.vars.items():
                setattr(layer, key, float(var.get()))
            layer.blend = tl.BLENDS[max(0, self.blend.current())]
            layer.enabled = bool(self.enabled.get())
            self.refresh()

    def drag(self, event):
        layer = self.selected()
        if layer and self.base:
            n, on = self.divisions(), bool(self.snap_on.get())
            layer.x = tl.snap(min(max(event.x / self.base.width, 0), 1), n, on)
            layer.y = tl.snap(min(max(event.y / self.base.height, 0), 1), n, on)
            self.vars['x'].set(layer.x)
            self.vars['y'].set(layer.y)
            self.refresh()

    def divisions(self):
        return tl.GRID_CHOICES[max(0, self.grid_n.current())]

    def mirror(self):
        """Add a mirrored copy of the selected layer on the other side of the centre axis."""
        layer = self.selected()
        if not layer:
            return
        self.layers.append(tl.mirrored(layer))
        self.listbox.insert('end', Path(layer.path).name)
        self.listbox.selection_clear(0, 'end')
        self.listbox.selection_set('end')
        self.load_controls()
        self.refresh()
        self.history.record(self.layers)

    def draw_guides(self, size):
        """Helper lines on the preview only; they are never part of the composite that gets applied."""
        xs, ys = tl.guide_lines(size, self.divisions())
        centre = round(size[0] / 2)
        for x in xs:
            self.view.create_line(x, 0, x, size[1], fill='#ff4040' if x == centre else '#40c0ff',
                                  dash=() if x == centre else (2, 4))
        for y in ys:
            self.view.create_line(0, y, size[0], y, fill='#40c0ff', dash=(2, 4))
        layer = self.selected()
        if layer and layer.path in self.images:
            corners = tl.outline(self.images[layer.path], layer, size)
            self.view.create_polygon(*[c for pt in corners for c in pt], outline='#ffd000', fill='', width=2)
            self.view.create_oval(layer.x * size[0] - 3, layer.y * size[1] - 3,
                                  layer.x * size[0] + 3, layer.y * size[1] + 3, outline='#ffd000')

    def refresh(self):
        if not self.base:
            return
        if self.keep_job:                                # written shortly after the last change, not on every drag step
            self.win.after_cancel(self.keep_job)
        self.keep_job = self.win.after(500, self.keep)
        shown = tl.render(self.base, self.layers, self.images)
        self.photo = ImageTk.PhotoImage(ts.channel_image(shown, 'rgba' if self.show_alpha.get() else 'rgb'), master=self.win)
        self.view.configure(width=shown.width, height=shown.height)
        self.view.delete('all')
        self.view.create_image(0, 0, anchor='nw', image=self.photo)
        if self.show_uv.get():
            self.draw_uv(shown.size)
        if self.show_guides.get():
            self.draw_guides(shown.size)
        self.schedule_preview()

    def draw_uv(self, size):
        if self.head is None:
            from .head import Head
            try:
                self.head = Head(str(self.face_dir))
            except Exception as error:
                self.show_uv.set(False)
                messagebox.showerror(self.t('lay_title'), str(error), parent=self.win)
                return
        self.uv_photo = ImageTk.PhotoImage(uv_map.overlay(self.head, self.texture.get(), size), master=self.win)
        self.view.create_image(0, 0, anchor='nw', image=self.uv_photo)

    def schedule_preview(self):
        """3D live preview, debounced so dragging a slider does not start a render per pixel."""
        if not self.on_preview:
            return
        if not self.live.get():
            if self.shown_live:
                self.shown_live = False
                self.on_preview(None, None)
            return
        if self.preview_job:
            self.win.after_cancel(self.preview_job)
        self.preview_job = self.win.after(350, self.send_preview)

    def send_preview(self):
        self.preview_job = None
        if self.live.get() and self.layers and self.textures:
            self.shown_live = True
            images = self.images
            self.on_preview(self.texture.get(), tl.render(self.base_full, self.layers, images))

    def close(self):
        self.keep()
        if self.preview_job:
            self.win.after_cancel(self.preview_job)
        if self.on_preview and self.shown_live:
            self.on_preview(None, None)
        self.win.destroy()

    def save(self):
        target = filedialog.asksaveasfilename(parent=self.win, defaultextension='.json', filetypes=[('JSON', '*.json')])
        if target:
            tl.save_layers(self.layers, target)

    def load(self):
        source = filedialog.askopenfilename(parent=self.win, filetypes=[('JSON', '*.json')])
        if not source:
            return
        try:
            layers = tl.load_layers(source)
            images = {l.path: tl.load_png(l.path) for l in layers}
        except Exception as error:
            messagebox.showerror(self.t('lay_title'), str(error), parent=self.win)
            return
        self.layers, self.images = layers, images
        self.history.record(self.layers)
        self.listbox.delete(0, 'end')
        for layer in layers:
            self.listbox.insert('end', Path(layer.path).name)
        self.refresh()

    def apply(self):
        if not self.layers:
            messagebox.showinfo(self.t('lay_title'), self.t('lay_none'), parent=self.win)
            return
        folder = filedialog.askdirectory(parent=self.win, title=self.t('tex_import_to'))
        if not folder:
            return
        destination = Path(folder) / self.face_dir.name
        try:
            if tl.apply_to_copy(self.face_dir, self.texture.get(), self.layers, destination,
                                confirm=confirm_save(self.win, self.t, self.t('lay_title'))) is None:
                return
            messagebox.showinfo(self.t('lay_title'), self.t('lay_done', p=str(destination)), parent=self.win)
        except Exception as error:
            messagebox.showerror(self.t('lay_title'), str(error), parent=self.win)
