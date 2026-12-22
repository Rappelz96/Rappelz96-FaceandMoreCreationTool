"""Hairstyle library window: pick a donor hairstyle, preview it on the open face, write the result into a copy."""
import shutil
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from . import asset_catalog as catalog
from . import hair_swap, hairmatch
from .asset_browser import HAIR_TYPES
from .options import COLOURS, colour_label

PAGE = 12
COLUMNS = 4
THUMB = 112
COLOUR_FILTERS = ('dark', 'brown', 'light', 'red', 'grey')


class HairSwapWindow:
    def __init__(self, parent, translate, face_dir):
        self.t, self.face_dir = translate, Path(face_dir)
        self.lang = getattr(getattr(translate, '__self__', None), 'cfg', {}).get('lang', 'de')
        self.cache = Path(hairmatch.ROOT) / 'cache' / 'asset-library'
        self.records = catalog.read_dict(self.cache / 'index.json')
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('hs_title'))
        self.win.transient(parent)
        self.selected = None
        self.page = 0
        self.photos = []
        self.preview_photo = None
        self.ref_uv = None
        top = ttk.Frame(self.win, padding=8)
        top.pack(side='left', fill='both')
        bar = ttk.Frame(top)
        bar.pack(fill='x')
        self.query = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.query, width=14)
        entry.pack(side='left')
        entry.bind('<KeyRelease>', lambda _e: self.filter_changed())
        self.type_names = {self.t('hair_cat_all'): '',
                           **{self.t('ab_beard' if k == 'beard' else 'hair_cat_' + k): k for k in HAIR_TYPES}}
        self.type_box = self.dropdown(bar, self.type_names)
        self.colour_names = {self.t('hair_cat_all'): '', **{self.t('ab_' + k): k for k in COLOUR_FILTERS}}
        self.colour_box = self.dropdown(bar, self.colour_names)
        self.grid = ttk.Frame(top)
        self.grid.pack(fill='both', expand=True, pady=6)
        nav = ttk.Frame(top)
        nav.pack(fill='x')
        ttk.Button(nav, text='<', width=3, command=lambda: self.move(-1)).pack(side='left')
        self.page_label = ttk.Label(nav, text='')
        self.page_label.pack(side='left', expand=True)
        ttk.Button(nav, text='>', width=3, command=lambda: self.move(1)).pack(side='left')
        side = ttk.Frame(self.win, padding=8)
        side.pack(side='left', fill='y')
        self.view = tk.Label(side, width=48, height=22, relief='sunken')
        self.view.pack()
        self.info = ttk.Label(side, text='', wraplength=340, justify='left')
        self.info.pack(fill='x', pady=4)
        ttk.Label(side, text=self.t('hs_colour')).pack(anchor='w')
        self.colour = ttk.Combobox(side, state='readonly', width=24,
                                   values=[colour_label(key, self.lang) if key else self.t('hs_keep') for key, *_ in COLOURS])
        self.colour.current(0)
        self.colour.pack(anchor='w')
        self.beard = tk.BooleanVar(value=False)
        ttk.Checkbutton(side, text=self.t('hs_beard'), variable=self.beard).pack(anchor='w', pady=(6, 0))
        ttk.Button(side, text=self.t('hs_preview'), command=self.preview).pack(fill='x', pady=(8, 2))
        ttk.Button(side, text=self.t('hs_write'), style='Accent.TButton', command=self.write).pack(fill='x', pady=2)
        ttk.Label(side, text=self.t('hs_note'), wraplength=340, justify='left', foreground='#888888').pack(fill='x', pady=6)
        if not self.records:
            self.info.configure(text=self.t('hs_no_library'))
        self.filter_changed()

    def dropdown(self, parent, names):
        box = ttk.Combobox(parent, state='readonly', width=13, values=list(names))
        box.current(0)
        box.pack(side='left', padx=(4, 0))
        box.bind('<<ComboboxSelected>>', lambda _e: self.filter_changed())
        return box

    def donors(self):
        own = self.face_dir.name
        query = self.query.get().strip()
        category = self.type_names.get(self.type_box.get(), '')
        colour = self.colour_names.get(self.colour_box.get(), '')
        rows = [r for r in self.records.values()
                if r.get('compatible') and 'hair_high.fmdl' in r.get('models', []) and r['id'] != own
                and Path(r['path']).joinpath('#Win/face.fpk').is_file()
                and catalog.matches(r, query, 'hair', category, colour, {})]
        return sorted(rows, key=lambda r: (not r['id'].isdecimal(), int(r['id']) if r['id'].isdecimal() else r['id']))

    def filter_changed(self):
        self.page = 0
        self.draw()

    def move(self, offset):
        pages = max(1, -(-len(self.donors()) // PAGE))
        self.page = min(max(self.page + offset, 0), pages - 1)
        self.draw()

    def draw(self):
        rows = self.donors()
        pages = max(1, -(-len(rows) // PAGE))
        self.page = min(self.page, pages - 1)
        self.page_label.configure(text=self.t('hs_page', a=self.page + 1, b=pages, n=len(rows)))
        for child in self.grid.winfo_children():
            child.destroy()
        self.photos = []
        for index, record in enumerate(rows[self.page * PAGE:(self.page + 1) * PAGE]):
            image = catalog.preview(record, 'hair', THUMB, self.cache)
            photo = ImageTk.PhotoImage(image.convert('RGBA').resize((THUMB, THUMB)) if image else
                                       Image.new('RGBA', (THUMB, THUMB), (60, 60, 60, 255)), master=self.win)
            self.photos.append(photo)
            ttk.Button(self.grid, image=photo, text=record['id'], compound='top',
                       command=lambda r=record: self.select(r)).grid(row=index // COLUMNS, column=index % COLUMNS, padx=2, pady=2)

    def select(self, record):
        self.selected = record
        self.info.configure(text=f"{record['id']} · {record['path']}")

    def ready(self):
        if not self.selected:
            self.info.configure(text=self.t('hs_none_selected'))
            return False
        return True

    def options(self):
        key = COLOURS[max(0, self.colour.current())][0]
        return dict(colour=key or None, keep_beard=bool(self.beard.get()))

    def ref(self):
        if self.ref_uv is None:
            self.ref_uv = hairmatch.reference_uvs(str(self.face_dir))
        return self.ref_uv

    def swap_into(self, destination):
        return hair_swap.swap_hair(self.face_dir, self.selected['path'], destination, ref_uv=self.ref(), **self.options())

    def preview(self):
        if not self.ready():
            return
        self.win.configure(cursor='watch')
        self.info.configure(text=self.t('hs_working'))
        self.win.update_idletasks()
        scratch = Path(tempfile.mkdtemp(prefix='faceforge-hairswap-'))
        try:
            folder = self.swap_into(scratch / self.face_dir.name)
            image = catalog.donor_thumbnail(folder, 360, scratch / 'thumb')
            if image is not None:
                self.preview_photo = ImageTk.PhotoImage(image.convert('RGBA'), master=self.win)
                self.view.configure(image=self.preview_photo, width=image.width, height=image.height)
            self.info.configure(text=f"{self.selected['id']}")
        except Exception as error:  # noqa: BLE001 (unusable donors raise HairError)
            self.info.configure(text=self.t('hs_problem', e=str(error)))
        finally:
            self.win.configure(cursor='')
            shutil.rmtree(scratch, ignore_errors=True)

    def write(self):
        if not self.ready():
            return
        folder = filedialog.askdirectory(parent=self.win, title=self.t('tex_import_to'))
        if not folder:
            return
        destination = Path(folder) / self.face_dir.name
        self.win.configure(cursor='watch')
        self.win.update_idletasks()
        try:
            self.swap_into(destination)
            messagebox.showinfo(self.t('hs_title'), self.t('hs_done', p=str(destination)), parent=self.win)
        except Exception as error:  # noqa: BLE001
            messagebox.showerror(self.t('hs_title'), self.t('hs_problem', e=str(error)), parent=self.win)
        finally:
            self.win.configure(cursor='')
