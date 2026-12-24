"""Hairstyle library window: pick a donor hairstyle, preview it on the open face, write the result into a copy."""
import queue
import shutil
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, ttk

from PIL import Image, ImageTk

from . import asset_catalog as catalog
from . import hair_presets, hair_swap, hairmatch
from .asset_browser import HAIR_TYPES
from .options import COLOURS, colour_label

PAGE = 12
COLUMNS = 4
THUMB = 112
COLOUR_FILTERS = ('dark', 'brown', 'light', 'red', 'grey')


class HairSwapWindow:
    def __init__(self, parent, translate, face_dir, report=None, cache=None):
        """report(text, fraction): shows the progress on the page that opened the window (fraction None = busy, False =
        finished); cache: the asset library folder (default: the program's own)."""
        self.t, self.face_dir = translate, Path(face_dir)
        self.report = report or (lambda *_: None)
        self.lang = getattr(getattr(translate, '__self__', None), 'cfg', {}).get('lang', 'de')
        self.cache = Path(cache) if cache else Path(hairmatch.ROOT) / 'cache' / 'asset-library'
        self.records = catalog.read_dict(self.cache / 'index.json')
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('hs_title'))
        self.win.transient(parent)
        self.selected = None
        self.page = 0
        self.photos = []
        self.preview_photo = None
        self.before_photo = None
        self.showing_after = True
        self.custom = None                      # (r, g, b) of the free colour
        self.ref_uv = None
        top = ttk.Frame(self.win, padding=8)
        top.pack(side='left', fill='both')
        bar = ttk.Frame(top)
        bar.pack(fill='x')
        self.query = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.query, width=14)
        entry.pack(side='left')
        entry.bind('<KeyRelease>', lambda _e: self.filter_changed())
        self.category = tk.StringVar(value='')
        self.queue = queue.SimpleQueue()
        self.generation = 0
        self.busy = False
        self.colour_names = {self.t('hair_cat_all'): '', **{self.t('ab_' + k): k for k in COLOUR_FILTERS}}
        self.colour_box = self.dropdown(bar, self.colour_names)
        ttk.Button(bar, text=self.t('hs_add_folder'), command=self.add_folder).pack(side='right')
        self.chips = ttk.Frame(top)                 # one button per hairstyle category, with the number of styles
        self.chips.pack(fill='x', pady=(6, 0))
        self.chip_buttons = {}
        for index, key in enumerate(('',) + tuple(HAIR_TYPES)):
            button = ttk.Radiobutton(self.chips, style='Toolbutton', variable=self.category, value=key,
                                     command=self.filter_changed)
            button.grid(row=index // 5, column=index % 5, padx=2, pady=2, sticky='ew')
            self.chip_buttons[key] = button
        self.grid = ttk.Frame(top)
        self.grid.pack(fill='both', expand=True, pady=6)
        nav = ttk.Frame(top)
        nav.pack(fill='x')
        ttk.Button(nav, text='<', width=3, command=lambda: self.move(-1)).pack(side='left')
        self.page_label = ttk.Label(nav, text='')
        self.page_label.pack(side='left', expand=True)
        ttk.Button(nav, text='>', width=3, command=lambda: self.move(1)).pack(side='left')
        self.progress = ttk.Progressbar(top, mode='determinate', maximum=1.0)
        self.progress_text = ttk.Label(top, text='', style='Hint.TLabel')
        from .ui_style import scroll_column
        side = ttk.Frame(scroll_column(self.win, side='left', fill='y'), padding=8)
        side.pack(fill='both', expand=True)
        self.view = tk.Label(side, width=48, height=22, relief='sunken')
        self.view.pack()
        self.info = ttk.Label(side, text='', wraplength=340, justify='left')
        self.info.pack(fill='x', pady=4)
        ttk.Label(side, text=self.t('hs_colour')).pack(anchor='w')
        self.colour_values = [colour_label(key, self.lang) if key else self.t('hs_keep') for key, *_ in COLOURS]
        self.colour = ttk.Combobox(side, state='readonly', width=24, values=self.colour_values + [self.t('hs_custom')])
        self.colour.current(0)
        self.colour.pack(anchor='w')
        self.colour.bind('<<ComboboxSelected>>', self.colour_picked)
        self.beard = tk.BooleanVar(value=False)
        ttk.Checkbutton(side, text=self.t('hs_beard'), variable=self.beard).pack(anchor='w', pady=(6, 0))
        ttk.Button(side, text=self.t('hs_preview'), command=self.preview).pack(fill='x', pady=(8, 2))
        self.toggle = ttk.Button(side, text=self.t('hs_toggle'), command=self.toggle_view, state='disabled')
        self.toggle.pack(fill='x', pady=2)
        presets = ttk.LabelFrame(side, text=self.t('hs_preset'), padding=4)
        presets.pack(fill='x', pady=(6, 2))
        self.preset_box = ttk.Combobox(presets, state='readonly', width=22)
        self.preset_box.pack(side='left')
        ttk.Button(presets, text=self.t('hs_preset_load'), width=7, command=self.load_preset).pack(side='left', padx=2)
        ttk.Button(presets, text='\u2715', width=3, command=self.delete_preset).pack(side='left')
        saver = ttk.Frame(side)
        saver.pack(fill='x')
        self.preset_name = tk.StringVar()
        ttk.Entry(saver, textvariable=self.preset_name, width=22).pack(side='left')
        ttk.Button(saver, text=self.t('hs_preset_save'), command=self.save_preset).pack(side='left', padx=2)
        self.refresh_presets()
        ttk.Button(side, text=self.t('hs_write'), command=self.write).pack(fill='x', pady=2)
        ttk.Button(side, text='OK', style='Accent.TButton', command=lambda: self.write(close=True)).pack(fill='x', pady=2)
        ttk.Label(side, text=self.t('hs_note'), wraplength=340, justify='left', foreground='#888888').pack(fill='x', pady=6)
        self.win.geometry('+40+10')          # size follows the content, the side column scrolls
        if not self.records:
            self.info.configure(text=self.t('hs_no_library'))
        self.cells = {}
        self.count_chips()
        self.win.after(50, self.poll)
        self.filter_changed()
        from .window_memory import remember
        remember(self.win, 'hair_swap', size=False)

    def dropdown(self, parent, names):
        box = ttk.Combobox(parent, state='readonly', width=13, values=list(names))
        box.current(0)
        box.pack(side='left', padx=(4, 0))
        box.bind('<<ComboboxSelected>>', lambda _e: self.filter_changed())
        return box

    def preferences(self):
        """Favourites and own categories, written by the asset browser and the Hair Studio."""
        return catalog.read_dict(self.cache.parent.parent / 'Data' / 'asset-library.json')

    def donors(self):
        own = self.face_dir.name
        query = self.query.get().strip()
        category = self.category.get()
        colour = self.colour_names.get(self.colour_box.get(), '')
        rows = [r for r in self.records.values()
                if r.get('compatible') and 'hair_high.fmdl' in r.get('models', []) and r['id'] != own
                and Path(r['path']).joinpath('#Win/face.fpk').is_file()
                and catalog.matches(r, query, 'hair', category, colour, self.preferences())]
        return sorted(rows, key=lambda r: (not r['id'].isdecimal(), int(r['id']) if r['id'].isdecimal() else r['id']))

    def filter_changed(self):
        self.page = 0
        self.draw()

    def add_folder(self):
        """Add more hairstyles to the library: read a folder of face folders in the background."""
        if self.busy:
            return
        folder = filedialog.askdirectory(parent=self.win, title=self.t('hs_add_folder'))
        if not folder:
            return
        self.busy = True
        self.busy_state(self.t('hs_scanning', a=0, b=1), None)

        def work():
            try:
                catalog.scan([folder], self.cache, merge=True, workers=4,
                             progress=lambda a, b: self.queue.put(('scan', 0, a, b, False)))
            except Exception:  # noqa: BLE001 (an unreadable folder just adds nothing)
                pass
            self.queue.put(('scan', 0, 0, 0, True))
        threading.Thread(target=work, daemon=True).start()

    def count_chips(self):
        """Write the number of available styles on every category button (colour and search ignored)."""
        own = self.face_dir.name
        preferences = self.preferences()
        usable = [r for r in self.records.values()
                  if r.get('compatible') and 'hair_high.fmdl' in r.get('models', []) and r['id'] != own]
        for key, button in self.chip_buttons.items():
            name = self.t('hair_cat_all') if not key else self.t('ab_beard' if key == 'beard' else 'hair_cat_' + key)
            number = len(usable) if not key else sum(1 for r in usable if catalog.matches(r, '', 'hair', key, '', preferences))
            button.configure(text=f'{name} ({number})')

    # ----------------------------------------------------------- background work with a visible progress
    def busy_state(self, text, fraction):
        """Show progress under the grid and on the page that opened this window."""
        if fraction is False:
            self.progress.pack_forget()
            self.progress_text.pack_forget()
            self.progress.stop()
        else:
            if not self.progress.winfo_ismapped():
                self.progress_text.pack(fill='x')
                self.progress.pack(fill='x', pady=(0, 4))
            if fraction is None:
                self.progress.configure(mode='indeterminate')
                self.progress.start(14)
            else:
                self.progress.stop()
                self.progress.configure(mode='determinate', value=fraction)
            self.progress_text.configure(text=text)
        self.report(text, fraction)

    def poll(self):
        try:
            while True:
                kind, generation, *data = self.queue.get_nowait()
                if kind == 'thumb' and generation == self.generation:
                    index, image, done, total = data
                    button = self.cells.get(index)
                    if button is not None and button.winfo_exists():
                        photo = ImageTk.PhotoImage(image.convert('RGBA').resize((THUMB, THUMB)) if image else
                                                   Image.new('RGBA', (THUMB, THUMB), (60, 60, 60, 255)), master=self.win)
                        self.photos.append(photo)
                        button.configure(image=photo)
                    if done >= total:
                        self.busy_state('', False)
                    else:
                        self.busy_state(self.t('hs_loading', a=done, b=total), done / total)
                elif kind == 'preview':
                    self.preview_done(*data)
                elif kind == 'scan':
                    done, total, finished = data
                    if finished:
                        self.records = catalog.read_dict(self.cache / 'index.json')
                        self.count_chips()
                        self.busy_state('', False)
                        self.busy = False
                        self.info.configure(text=self.t('hs_added', n=len(self.records)))
                        self.filter_changed()
                    else:
                        self.busy_state(self.t('hs_scanning', a=done, b=max(total, 1)), done / max(total, 1))
        except queue.Empty:
            pass
        if self.win.winfo_exists():
            self.win.after(50, self.poll)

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
        self.cells = {}
        self.generation += 1
        shown = rows[self.page * PAGE:(self.page + 1) * PAGE]
        blank = ImageTk.PhotoImage(Image.new('RGBA', (THUMB, THUMB), (50, 54, 60, 255)), master=self.win)
        self.photos.append(blank)
        for index, record in enumerate(shown):
            button = ttk.Button(self.grid, image=blank, text=record['id'], compound='top',
                                command=lambda r=record: self.select(r))
            button.grid(row=index // COLUMNS, column=index % COLUMNS, padx=2, pady=2)
            self.cells[index] = button
        if shown:
            self.busy_state(self.t('hs_loading', a=0, b=len(shown)), 0.0)
            threading.Thread(target=self.load_thumbnails, args=(self.generation, shown), daemon=True).start()
        else:
            self.busy_state('', False)

    def load_thumbnails(self, generation, records):
        """Worker thread: the previews of one page (from the cache, else rendered), reported one by one."""
        for index, record in enumerate(records):
            if generation != self.generation:
                return
            try:
                image = catalog.preview(record, 'hair', THUMB, self.cache)
            except Exception:  # noqa: BLE001 (an unreadable donor shows a grey tile)
                image = None
            self.queue.put(('thumb', generation, index, image, index + 1, len(records)))

    def select(self, record):
        self.selected = record
        self.info.configure(text=f"{record['id']} · {record['path']}")

    def ready(self):
        if not self.selected:
            self.info.configure(text=self.t('hs_none_selected'))
            return False
        return True

    def colour_picked(self, _event=None):
        if self.colour.current() != len(self.colour_values):
            return
        chosen = colorchooser.askcolor(color=hair_presets.to_hex(self.custom) if self.custom else None,
                                       parent=self.win, title=self.t('hs_pick_title'))
        if chosen and chosen[0]:
            self.set_custom(tuple(int(v) for v in chosen[0]))
        else:
            self.colour.current(0 if self.custom is None else len(self.colour_values))

    def set_custom(self, rgb):
        self.custom = tuple(rgb)
        self.colour.configure(values=self.colour_values + [f"{self.t('hs_custom')} {hair_presets.to_hex(rgb)}"])
        self.colour.current(len(self.colour_values))

    def colour_choice(self):
        """None (donor colour), a colour name, or (r, g, b)."""
        index = self.colour.current()
        if index >= len(self.colour_values):
            return self.custom
        return COLOURS[max(0, index)][0] or None

    def options(self):
        return dict(colour=self.colour_choice(), keep_beard=bool(self.beard.get()))

    def toggle_view(self):
        self.showing_after = not self.showing_after
        self.show()

    def show(self):
        photo = self.preview_photo if self.showing_after else self.before_photo
        if photo is not None:
            self.view.configure(image=photo, width=photo.width(), height=photo.height())
            self.info.configure(text=self.t('ed_after' if self.showing_after else 'ed_before'))

    def refresh_presets(self, pick=None):
        names = sorted(hair_presets.load())
        self.preset_box.configure(values=names)
        if pick in names:
            self.preset_box.set(pick)
        elif self.preset_box.get() not in names:
            self.preset_box.set('')

    def save_preset(self):
        if not self.ready():
            return
        try:
            name = hair_presets.save(self.preset_name.get(), self.selected['id'], self.colour_choice(), self.beard.get())
        except hair_presets.PresetError:
            self.info.configure(text=self.t('hs_preset_bad'))
            return
        self.refresh_presets(name)
        self.info.configure(text=self.t('hs_preset_saved', n=name))

    def load_preset(self):
        item = hair_presets.load().get(self.preset_box.get())
        if item is None:
            return
        record = next((r for r in self.donors() if r['id'] == item['donor']), None)
        if record is None:
            self.info.configure(text=self.t('hs_preset_missing', id=item['donor']))
            return
        self.select(record)
        colour = item['colour']
        if isinstance(colour, list):
            self.set_custom(colour)
        else:
            keys = [key for key, *_ in COLOURS]
            self.colour.configure(values=self.colour_values + [self.t('hs_custom')])
            self.colour.current(keys.index(colour or ''))
        self.beard.set(item['beard'])

    def delete_preset(self):
        name = self.preset_box.get()
        if name and hair_presets.delete(name):
            self.refresh_presets()

    def ref(self):
        if self.ref_uv is None:
            self.ref_uv = hairmatch.reference_uvs(str(self.face_dir))
        return self.ref_uv

    def swap_into(self, destination):
        return hair_swap.swap_hair(self.face_dir, self.selected['path'], destination, ref_uv=self.ref(), **self.options())

    def preview(self):
        """Compute the swapped face in a worker thread (the window stays usable, progress shows here and on the page)."""
        if not self.ready() or self.busy:
            return
        self.busy = True
        self.win.configure(cursor='watch')
        self.info.configure(text=self.t('hs_working'))
        self.busy_state(self.t('hs_calc'), None)
        options, donor = self.options(), self.selected['path']
        threading.Thread(target=self.compute_preview, args=(donor, options), daemon=True).start()

    def compute_preview(self, donor, options):
        scratch = Path(tempfile.mkdtemp(prefix='faceforge-hairswap-'))
        try:
            folder = hair_swap.swap_hair(self.face_dir, donor, scratch / self.face_dir.name, ref_uv=self.ref(), **options)
            image = catalog.donor_thumbnail(folder, 360, scratch / 'thumb')
            before = catalog.donor_thumbnail(self.face_dir, 360, scratch / 'before') if image is not None else None
            self.queue.put(('preview', 0, image, before, None))
        except Exception as error:  # noqa: BLE001 (unusable donors raise HairError)
            self.queue.put(('preview', 0, None, None, str(error)))
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def preview_done(self, image, before, error):
        self.busy = False
        self.win.configure(cursor='')
        self.busy_state('', False)
        if error is not None:
            self.info.configure(text=self.t('hs_problem', e=error))
            return
        if image is not None:
            self.preview_photo = ImageTk.PhotoImage(image.convert('RGBA'), master=self.win)
            self.before_photo = ImageTk.PhotoImage(before.convert('RGBA'), master=self.win) if before is not None else None
            self.showing_after = True
            self.toggle.configure(state='normal' if self.before_photo is not None else 'disabled')
            self.show()
        self.info.configure(text=f"{self.selected['id']} · {self.t('ed_after')}")

    def write(self, close=False):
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
            if close:
                self.win.destroy()
        except Exception as error:  # noqa: BLE001
            messagebox.showerror(self.t('hs_title'), self.t('hs_problem', e=str(error)), parent=self.win)
        finally:
            if self.win.winfo_exists():
                self.win.configure(cursor='')
