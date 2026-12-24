"""Skin colour dialog: target tone, match, edge softness, brightness, warmth, live preview, result into a copy."""
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, ttk

from PIL import Image, ImageTk

from . import skin_color as sc
from . import texture_studio as ts
from .texture_studio_ui import confirm_save


class SkinColorDialog:
    SIZE = 480

    def __init__(self, parent, translate, face_dir):
        self.t, self.face_dir = translate, Path(face_dir)
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('sc_title'))
        self.win.transient(parent)
        self.textures = [s for s, _p in ts.list_textures(self.face_dir)]
        self.target_rgb = None
        self.base_full = self.base = self.photo = None
        self.weights_cache = None
        self.median = None
        try:
            from .hairmatch import reference_uvs
            self.ref_uv = reference_uvs(str(self.face_dir))
        except Exception as error:  # noqa: BLE001 (the head may not give reference points)
            self.ref_uv = None
            messagebox.showerror(self.t('sc_title'), self.t('sc_no_ref', e=str(error)), parent=self.win)
        side = ttk.Frame(self.win, padding=8)
        side.pack(side='left', fill='y')
        self.texture = ttk.Combobox(side, state='readonly', values=self.textures, width=26)
        if self.textures:
            self.texture.current(self.textures.index('face_bsm_alp') if 'face_bsm_alp' in self.textures else 0)
        self.texture.pack(fill='x')
        self.texture.bind('<<ComboboxSelected>>', lambda _e: self.load_base())
        ttk.Label(side, text=self.t('sc_target')).pack(anchor='w', pady=(8, 0))
        row = ttk.Frame(side)
        row.pack(fill='x')
        self.swatch = tk.Label(row, width=4, relief='sunken', bg='#808080')
        self.swatch.pack(side='left', padx=(0, 4))
        ttk.Button(row, text=self.t('sc_pick'), command=self.pick_colour).pack(side='left', fill='x', expand=True)
        ttk.Button(row, text=self.t('sc_from_face'), command=self.pick_face).pack(side='left', fill='x', expand=True, padx=(4, 0))
        self.vars = {}
        for key, low, high, start in (('match', 0, 100, 0), ('softness', 0, 100, 50),
                                      ('brightness', sc.BRIGHTNESS[0], sc.BRIGHTNESS[1], 0),
                                      ('warmth', sc.WARMTH[0], sc.WARMTH[1], 0)):
            label = ttk.Label(side, text=self.t('sc_' + key))
            label.pack(anchor='w', pady=(6, 0))
            var = tk.DoubleVar(value=start)
            ttk.Scale(side, from_=low, to=high, variable=var, command=lambda _v: self.refresh()).pack(fill='x')
            self.vars[key] = var
        self.original = tk.BooleanVar(value=False)
        ttk.Checkbutton(side, text=self.t('sc_original'), variable=self.original, command=self.refresh).pack(anchor='w', pady=(6, 0))
        ttk.Button(side, text=self.t('sc_reset'), command=self.reset).pack(fill='x', pady=(8, 0))
        ttk.Button(side, text=self.t('sc_apply'), style='Accent.TButton', command=self.apply).pack(fill='x', pady=(6, 2))
        self.info = ttk.Label(side, text='', wraplength=230, justify='left')
        self.info.pack(fill='x')
        ttk.Label(side, text=self.t('sc_note'), wraplength=230, justify='left', foreground='#888888').pack(fill='x', pady=6)
        self.view = tk.Label(self.win)
        self.view.pack(side='left', padx=8, pady=8)
        self.load_base()
        from .window_memory import remember
        remember(self.win, 'skin_colour', size=False)

    def load_base(self):
        from pesfmt.ftex import Ftex
        if not self.textures:
            return
        stem = self.texture.get()
        self.base_full = Ftex.read(ts.texture_dir(self.face_dir) / (stem + '.ftex')).image().convert('RGBA')
        self.base = self.base_full.copy()
        self.base.thumbnail((self.SIZE, self.SIZE))
        self.weights_cache = None
        self.median = sc.measure(self.base_full, sc.seed_weights(sc.WORK, self.ref_uv)) if self.ref_uv else None
        self.refresh()

    def reset(self):
        for key, start in (('match', 0), ('softness', 50), ('brightness', 0), ('warmth', 0)):
            self.vars[key].set(start)
        self.original.set(False)
        self.refresh()

    def softness(self):
        return float(self.vars['softness'].get()) / 100.0

    def weights(self, image):
        key = (id(image), round(self.softness(), 2))
        if not self.weights_cache or self.weights_cache[0] != key:
            self.weights_cache = (key, sc.skin_weights(image, self.ref_uv, self.softness(), self.median))
        return self.weights_cache[1]

    def delta(self):
        target = sc.rgb_to_lab(self.target_rgb) if self.target_rgb else None
        return sc.offset(self.median, target, float(self.vars['match'].get()) / 100.0,
                         float(self.vars['brightness'].get()), float(self.vars['warmth'].get()))

    def set_target(self, rgb):
        self.target_rgb = tuple(int(v) for v in rgb)
        self.swatch.configure(bg='#%02x%02x%02x' % self.target_rgb)
        if self.vars['match'].get() == 0:
            self.vars['match'].set(100)
        self.refresh()

    def pick_colour(self):
        chosen = colorchooser.askcolor(parent=self.win, color='#c08c78')
        if chosen and chosen[0]:
            self.set_target(chosen[0])

    def pick_face(self):
        """Take the skin tone of another face (same texture of that face folder, measured with this face's mask)."""
        from pesfmt.ftex import Ftex
        folder = filedialog.askdirectory(parent=self.win, title=self.t('sc_from_face'))
        if not folder or not self.base_full or not self.ref_uv:
            return
        try:
            other = Ftex.read(ts.texture_dir(Path(folder)) / (self.texture.get() + '.ftex')).image().convert('RGBA')
            other.thumbnail((self.SIZE, self.SIZE))
            lab = sc.measure(other, sc.seed_weights(sc.WORK, self.ref_uv))
            self.set_target(sc.lab_to_rgb(lab))
        except Exception as error:  # noqa: BLE001
            messagebox.showerror(self.t('sc_title'), str(error), parent=self.win)

    def refresh(self):
        if self.base is None or not self.ref_uv or self.median is None:
            return
        shown = self.base
        if not self.original.get():
            weights = self.weights(self.base)
            delta = self.delta()
            shown = Image.fromarray(sc.retone(self.base, weights, delta), 'RGBA')
            self.info.configure(text=self.t('sc_info', l=round(float(delta[0]), 1), a=round(float(delta[1]), 1),
                                            b=round(float(delta[2]), 1)))
        self.photo = ImageTk.PhotoImage(ts.channel_image(shown, 'rgb'), master=self.win)
        self.view.configure(image=self.photo)

    def apply(self):
        if not self.ref_uv or self.base_full is None or self.median is None:
            return
        folder = filedialog.askdirectory(parent=self.win, title=self.t('tex_import_to'))
        if not folder:
            return
        destination = Path(folder) / self.face_dir.name
        try:
            weights = sc.skin_weights(self.base_full, self.ref_uv, self.softness(), self.median)
            delta = self.delta()
            result = Image.fromarray(sc.retone(self.base_full, weights, delta), 'RGBA')
            with tempfile.TemporaryDirectory(prefix='faceforge-skin-') as scratch:
                png = Path(scratch) / 'skin.png'
                result.save(png)
                written = ts.import_png(self.face_dir, self.texture.get(), png, destination,
                                        confirm_save(self.win, self.t, self.t('sc_title')))
            if written is None:
                return
            messagebox.showinfo(self.t('sc_title'), self.t('sc_done', p=str(destination)), parent=self.win)
        except Exception as error:  # noqa: BLE001
            messagebox.showerror(self.t('sc_title'), str(error), parent=self.win)
