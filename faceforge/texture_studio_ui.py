"""Texture Studio window: texture list, channel view, before/after slider, PNG export and import into a copy."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

from PIL import Image, ImageTk

from . import texture_studio as ts
from . import uv_map


def confirm_save(win, t, title):
    """Callback for import_png: shows what would be written and asks before writing."""
    def ask(s):
        def size(n):
            return f'{n / 1024:.0f} KB' if n < 1024 * 1024 else f'{n / 1024 / 1024:.2f} MB'
        share = '0' if not s['share'] else '< 0.1' if s['share'] < 0.1 else f"{s['share']:.1f}"
        return messagebox.askokcancel(title, t('tex_confirm', name=s['name'], info=uv_map.texture_info(s['texture']),
                                               old=size(s['old_size']), new=size(s['new_size']), share=share),
                                      parent=win)
    return ask


class TextureStudio:
    SIZE = 512

    def __init__(self, parent, translate, face_dir, original_dir=None):
        self.t = translate
        self.face_dir = Path(face_dir)
        self.original_dir = Path(original_dir) if original_dir and Path(original_dir).is_dir() else None
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('tex_title'))
        self.win.transient(parent)
        self.textures = ts.list_textures(self.face_dir)
        side = ttk.Frame(self.win, padding=8)
        side.pack(side='left', fill='y')
        self.listbox = tk.Listbox(side, width=26, height=14, exportselection=False)
        for stem, _ in self.textures:
            self.listbox.insert('end', stem)
        self.listbox.pack(fill='y')
        self.listbox.bind('<<ListboxSelect>>', lambda _e: self.refresh())
        self.info = ttk.Label(side, wraplength=200, justify='left')
        self.info.pack(fill='x', pady=4)
        ttk.Label(side, text=self.t('tex_channel')).pack(anchor='w')
        self.channel = ttk.Combobox(side, state='readonly', values=[c.upper() for c in ts.CHANNELS], width=8)
        self.channel.current(0)
        self.channel.pack(anchor='w')
        self.channel.bind('<<ComboboxSelected>>', lambda _e: self.refresh())
        self.head, self.show_uv = None, tk.BooleanVar(value=False)
        ttk.Checkbutton(side, text=self.t('tex_uv'), variable=self.show_uv, command=self.refresh).pack(anchor='w', pady=(6, 0))
        self.split = tk.DoubleVar(value=0.0)
        self.slider = ttk.Scale(side, from_=0, to=1, variable=self.split, command=lambda _v: self.refresh())
        if self.original_dir:
            ttk.Label(side, text=self.t('tex_before_after')).pack(anchor='w', pady=(8, 0))
            self.slider.pack(fill='x')
        ttk.Button(side, text=self.t('tex_export'), command=self.export).pack(fill='x', pady=(10, 2))
        ttk.Button(side, text=self.t('tex_import'), command=self.import_copy).pack(fill='x')
        ttk.Label(side, text=self.t('tex_note'), wraplength=200, justify='left', foreground='#888888').pack(
            fill='x', pady=8)
        main = ttk.Frame(self.win)
        main.pack(side='left', fill='both', expand=True)
        self.view = ttk.Label(main)
        self.view.pack(padx=8, pady=8)
        holder = ttk.Frame(main)
        holder.pack(fill='x', padx=8, pady=(0, 8))
        canvas = tk.Canvas(holder, highlightthickness=0, width=1, height=1,
                           background=ttk.Style(self.win).lookup('TFrame', 'background') or None)
        canvas.pack(fill='x')
        self.strip = ttk.Frame(canvas)
        canvas.create_window(0, 0, window=self.strip, anchor='nw')
        self.thumbs = []
        for index, (stem, path) in enumerate(self.textures):
            try:
                from pesfmt.ftex import Ftex
                small = ts.channel_image(Ftex.read(path).image(), 'rgba')
                small.thumbnail((72, 72))
                photo = ImageTk.PhotoImage(small, master=self.win)
            except Exception:
                continue
            self.thumbs.append(photo)
            cell = ttk.Frame(self.strip)
            cell.pack(side='left', padx=3)
            button = ttk.Button(cell, image=photo, style='Icon.TButton', command=lambda i=index: self.select(i))
            button.pack()
            ttk.Label(cell, text=stem.replace('_alp', '')[:12]).pack()
        self.fit_strip(holder, canvas)
        if self.textures:
            self.listbox.selection_set(0)
            self.refresh()
        from .window_memory import remember
        remember(self.win, 'texture_studio', size=False)

    def fit_strip(self, holder, canvas):
        """One row of small pictures; it scrolls sideways when the screen is narrower than the row."""
        self.strip.update_idletasks()
        wanted, limit = self.strip.winfo_reqwidth(), self.win.winfo_screenwidth() - self.listbox.master.winfo_reqwidth() - 40
        canvas.configure(width=min(wanted, limit), height=self.strip.winfo_reqheight(),
                         scrollregion=(0, 0, wanted, self.strip.winfo_reqheight()), xscrollincrement=40)
        if wanted <= limit:
            return
        bar = ttk.Scrollbar(holder, orient='horizontal', command=canvas.xview)
        canvas.configure(xscrollcommand=bar.set)
        bar.pack(fill='x')

        def wheel(event):
            if str(event.widget).startswith(str(holder)):
                canvas.xview_scroll(-2 if event.delta > 0 else 2, 'units')
        self.win.bind('<MouseWheel>', wheel)

    def select(self, index):
        self.listbox.selection_clear(0, 'end')
        self.listbox.selection_set(index)
        self.refresh()

    def current(self):
        sel = self.listbox.curselection()
        return self.textures[sel[0]] if sel else None

    def refresh(self):
        item = self.current()
        if not item:
            return
        stem, path = item
        try:
            meta = ts.describe(path)
            from pesfmt.ftex import Ftex
            image = Ftex.read(path).image()
            shown = ts.channel_image(image, self.channel.get().lower())
            before = next((p for p in (self.original_dir / 'sourceimages' / '#windx11' / (stem + '.ftex'),
                                       self.original_dir / (stem + '.ftex')) if p.is_file()), None) \
                if self.original_dir else None
            if before and self.split.get() > 0:
                other = ts.channel_image(Ftex.read(before).image(), self.channel.get().lower())
                if other.size == shown.size:
                    shown = ts.compare_image(other, shown, self.split.get())
            self.info.configure(text=f"{stem}.ftex\n{meta['width']} × {meta['height']} · {meta['mips']} mips · fmt {meta['format']}")
            shown.thumbnail((self.SIZE, self.SIZE))
            if self.show_uv.get():
                shown = self.add_uv(stem, shown)
            self.photo = ImageTk.PhotoImage(shown, master=self.win)
            self.view.configure(image=self.photo)
        except Exception as error:
            self.info.configure(text=f'{stem}: {error}')

    def add_uv(self, stem, shown):
        """The UV lines over the picture, and in the info text how many triangles leave the texture."""
        try:
            if self.head is None:                        # the models are read only when asked for
                from .head import Head
                self.head = Head(str(self.face_dir))
            stem = ts.uv_stem(self.head, stem)
            out, total = ts.uv_outside(self.head, stem)
        except Exception as error:
            self.info.configure(text=f"{self.info.cget('text')}\n{error}")
            return shown
        note = self.t('tex_uv_none') if not total else \
            self.t('tex_uv_out', n=out, total=total) if out else self.t('tex_uv_ok')
        self.info.configure(text=f"{self.info.cget('text')}\n{note}")
        if not total:
            return shown
        lines = uv_map.overlay(self.head, stem, shown.size)
        return Image.alpha_composite(shown.convert('RGBA'), lines).convert('RGB')

    def export(self):
        item = self.current()
        if not item:
            return
        target = filedialog.asksaveasfilename(parent=self.win, defaultextension='.png', initialfile=item[0] + '.png',
                                              filetypes=[('PNG', '*.png')])
        if not target:
            return
        try:
            Path(target).unlink(missing_ok=True)         # the dialog already asked about replacing
            ts.export_png(item[1], target)
            messagebox.showinfo(self.t('tex_title'), self.t('tex_exported', p=target), parent=self.win)
        except Exception as error:
            messagebox.showerror(self.t('tex_title'), str(error), parent=self.win)

    def import_copy(self):
        item = self.current()
        if not item:
            return
        png = filedialog.askopenfilename(parent=self.win, filetypes=[('PNG', '*.png')])
        if not png:
            return
        folder = filedialog.askdirectory(parent=self.win, title=self.t('tex_import_to'))
        if not folder:
            return
        destination = Path(folder) / self.face_dir.name
        try:
            if ts.import_png(self.face_dir, item[0], png, destination,
                             confirm_save(self.win, self.t, self.t('tex_title'))) is None:
                return
            messagebox.showinfo(self.t('tex_title'), self.t('tex_imported', p=str(destination)), parent=self.win)
        except ValueError as error:
            messagebox.showerror(self.t('tex_title'), self.t('tex_size', e=str(error)), parent=self.win)
        except Exception as error:
            messagebox.showerror(self.t('tex_title'), str(error), parent=self.win)
