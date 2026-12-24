"""Hairstyle library window: pick a donor hairstyle, preview it on the open face, write the result into a copy."""
import queue
import shutil
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, ttk

from PIL import Image, ImageTk

from . import hair_same
from . import asset_catalog as catalog
from . import hair_gallery, hair_presets, hair_swap, hair_templates, hairmatch
from .asset_browser import HAIR_TYPES, STYLE_TYPES
from .options import COLOURS, colour_label

SIZES = {'S': (96, 6, 4), 'M': (128, 5, 3), 'L': (176, 4, 2)}     # picture size, columns, rows of one page
COLOUR_FILTERS = ('dark', 'brown', 'light', 'red', 'grey')


class HairSwapWindow:
    same = {}          # {record key: ids with the identical hairstyle}, set by the list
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
        self.thumb, self.columns, self.per_page = 128, 5, 15
        self.back = False
        self.gallery_uv = None
        self.pending = False                    # a style was clicked while another one was still being built
        self.photos = []
        self.preview_photo = None
        self.before_photo = None
        self.showing_after = True
        self.custom = None                      # (r, g, b) of the free colour
        self.ref_uv = None
        from .ui_style import scroll_column
        style = ttk.Style(self.win)             # the chosen category, view and size must be visible in every design
        accent = style.lookup('TileSelected.TButton', 'background') or '#3b82f6'
        on_accent = style.lookup('TileSelected.TButton', 'foreground') or '#ffffff'
        style.configure('Gallery.Toolbutton', anchor='w', padding=(8, 3))
        style.map('Gallery.Toolbutton', background=[('selected', accent), ('active', accent)],
                  foreground=[('selected', on_accent), ('active', on_accent)])
        self.chips = ttk.Frame(scroll_column(self.win, side='left', fill='y'), padding=(8, 8, 0, 8))
        self.chips.pack(fill='both', expand=True)    # the categories, with the number of styles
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
        views = ttk.Frame(top)
        views.pack(fill='x', pady=(6, 0))
        self.side_view = tk.BooleanVar(value=False)
        for value, key in ((False, '3d_front'), (True, '3d_back')):
            ttk.Radiobutton(views, text=self.t(key), style='Gallery.Toolbutton', variable=self.side_view, value=value,
                            command=self.set_view).pack(side='left', padx=(0, 2))
        self.size_name = tk.StringVar(value='M')
        for name in reversed(tuple(SIZES)):
            ttk.Radiobutton(views, text=name, width=3, style='Gallery.Toolbutton', variable=self.size_name, value=name,
                            command=self.set_size).pack(side='right', padx=(2, 0))
        self.chip_buttons = {}
        for index, key in enumerate(('',) + tuple(HAIR_TYPES)):
            button = ttk.Radiobutton(self.chips, style='Gallery.Toolbutton', variable=self.category, value=key,
                                     command=self.filter_changed)
            button.pack(fill='x')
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
        side = ttk.Frame(scroll_column(self.win, side='left', fill='y'), padding=8)
        side.pack(fill='both', expand=True)
        self.picture = 270 if self.win.winfo_screenwidth() >= 1600 else 210      # each of the two pictures
        ttk.Frame(side, width=2 * self.picture + 16, height=1).pack()      # the column does not grow later on
        pictures = ttk.Frame(side)
        pictures.pack()
        self.view_before = tk.Label(pictures, relief='sunken', compound='top')       # packed when there is a preview
        self.view = tk.Label(pictures, width=48, height=22, relief='sunken', compound='top')
        self.view.pack(side='right')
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
        self.beard_part = ttk.Combobox(side, state='readonly', width=24, values=[
            self.t(key) for key in ('hs_beard_all', 'hs_beard_moustache', 'hs_beard_chin')])
        self.beard_part.current(0)
        self.beard_part.pack(anchor='w', padx=(20, 0))
        self.beard_part.bind('<<ComboboxSelected>>', lambda _e: self.beard.set(True))     # a part means: take it
        self.mirror = tk.BooleanVar(value=False)
        ttk.Checkbutton(side, text=self.t('hs_mirror'), variable=self.mirror).pack(anchor='w')
        self.no_band = tk.BooleanVar(value=False)
        ttk.Checkbutton(side, text=self.t('hs_band'), variable=self.no_band).pack(anchor='w')
        ttk.Button(side, text=self.t('hs_preview'), command=self.preview).pack(fill='x', pady=(8, 2))
        self.toggle = ttk.Button(side, text=self.t('hs_toggle'), command=self.toggle_view, state='disabled')
        self.toggle.pack(fill='x', pady=2)
        self.side_by_side = tk.BooleanVar(value=True)
        ttk.Checkbutton(side, text=self.t('hs_side_by_side'), variable=self.side_by_side,
                        command=self.show).pack(anchor='w')
        for key in ('<Left>', '<Right>', '<Up>', '<Down>'):
            self.win.bind(key, self.arrow)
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
        self.win.geometry('+10+10')          # size follows the content, the side column scrolls
        if not self.records:
            self.info.configure(text=self.t('hs_no_library'))
        self.cells = {}
        self.count_chips()
        self.win.update_idletasks()
        self.side_width = self.chips.winfo_reqwidth() + side.winfo_reqwidth()
        self.fit_page()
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
        rows = sorted(rows, key=lambda r: (not r['id'].isdecimal(), int(r['id']) if r['id'].isdecimal() else r['id']))
        chosen = (self.selected['key'],) if getattr(self, 'selected', None) else ()
        shown, self.same = hair_same.collapse(rows, self.preferences(), keep=chosen)
        return shown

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
        """Write the number of available styles on every category button (colour and search ignored);
        a category without any style is not shown."""
        own = self.face_dir.name
        preferences = self.preferences()
        usable = [r for r in self.records.values()
                  if r.get('compatible') and 'hair_high.fmdl' in r.get('models', []) and r['id'] != own]
        for button in self.chip_buttons.values():
            button.pack_forget()
        for key, button in self.chip_buttons.items():
            name = self.t('hair_cat_all') if not key else self.t('ab_beard' if key == 'beard' else 'hair_cat_' + key)
            number = len(hair_same.collapse(usable if not key else
                                             [r for r in usable if catalog.matches(r, '', 'hair', key, '', preferences)])[0])
            button.configure(text=f'{name} ({number})')
            if number or not key or key == self.category.get():
                button.pack(fill='x')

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
                        size = (self.thumb, self.thumb)
                        photo = ImageTk.PhotoImage(image.convert('RGBA').resize(size) if image else
                                                   Image.new('RGBA', size, (60, 60, 60, 255)), master=self.win)
                        self.photos.append(photo)
                        button.configure(image=photo)
                    if done >= total:
                        self.busy_state('', False)
                    else:
                        self.busy_state(self.t('hs_loading', a=done, b=total), done / total)
                elif kind == 'template':
                    self.template_done(*data)
                elif kind == 'template_progress':
                    done, total = data
                    self.busy_state(self.t('hs_scanning', a=done, b=total), done / total)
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
        pages = max(1, -(-len(self.donors()) // self.per_page))
        self.page = min(max(self.page + offset, 0), pages - 1)
        self.draw()

    def draw(self):
        rows = self.donors()
        pages = max(1, -(-len(rows) // self.per_page))
        self.page = min(self.page, pages - 1)
        self.page_label.configure(text=self.t('hs_page', a=self.page + 1, b=pages, n=len(rows)))
        for child in self.grid.winfo_children():
            child.destroy()
        self.photos = []
        self.cells = {}
        self.generation += 1
        shown = rows[self.page * self.per_page:(self.page + 1) * self.per_page]
        blank = ImageTk.PhotoImage(Image.new('RGBA', (self.thumb, self.thumb), (50, 54, 60, 255)), master=self.win)
        self.photos.append(blank)
        for index, record in enumerate(shown):
            button = ttk.Button(self.grid, image=blank, text=self.tile_text(record), compound='top',
                                style=self.tile_style(record), command=lambda r=record: self.pick(r))
            button.grid(row=index // self.columns, column=index % self.columns, padx=2, pady=2)
            button.record_key = record['key']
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
                if self.gallery_uv is None:
                    self.gallery_uv = hair_gallery.reference(self.face_dir)
                image = hair_gallery.thumbnail(record, self.thumb, self.cache, self.gallery_uv, self.back) \
                    or catalog.preview(record, 'hair', self.thumb, self.cache)
            except Exception:  # noqa: BLE001 (an unreadable donor shows a grey tile)
                image = None
            self.queue.put(('thumb', generation, index, image, index + 1, len(records)))

    def set_view(self):
        self.back = bool(self.side_view.get())
        self.draw()

    def fit_page(self):
        """Tiles per row and page for the chosen size: fewer columns where the screen is too narrow."""
        self.thumb, columns, rows = SIZES[self.size_name.get()]
        free = self.win.winfo_screenwidth() - self.side_width - 70        # borders, paddings and scroll bars
        self.columns = max(2, min(columns, free // (self.thumb + 16)))
        self.per_page = self.columns * rows

    def set_size(self):
        self.fit_page()
        self.page = 0
        self.draw()

    def tile_text(self, record):
        """Inside a style category a question mark tells that the style is only a suggestion."""
        from .hair_suggest import category_of
        guessed = self.category.get() in STYLE_TYPES and category_of(record, self.preferences())[1]
        extra = f" +{len(self.same[record['key']])}" if record['key'] in self.same else ''
        return record['id'] + extra + ('  ?' if guessed else '')

    def tile_style(self, record):
        return 'TileSelected.TButton' if self.selected and self.selected['key'] == record['key'] else 'Tile.TButton'

    def style_note(self, record):
        """The style of a donor, marked when it is only a suggestion."""
        from .hair_suggest import category_of
        style, guessed = category_of(record, self.preferences())
        if not style:
            return ''
        title = self.t('hair_cat_suggested' if guessed else 'hair_cat_own')
        return f"\n{title}: {self.t('hair_cat_' + style) if style in STYLE_TYPES else style}"

    def select(self, record):
        self.selected = record
        also = self.same.get(record['key'])
        self.info.configure(text=f"{record['id']} · {record['path']}{self.style_note(record)}"
                                 + (f"\n{self.t('hair_same', ids=', '.join(also))}" if also else ''))
        for button in self.cells.values():
            if button.winfo_exists():
                button.configure(style=self.tile_style({'key': button.record_key}))

    def pick(self, record):
        """A click in the gallery: the style goes straight onto the open face (nothing is written)."""
        self.win.focus_set()                    # the arrow keys go on from here
        self.select(record)
        if self.busy:
            self.pending = True
        else:
            self.preview()

    def arrow(self, event):
        """Left / right: the previous or next style; up / down: one row of the gallery. Pages turn on their own."""
        if event.widget.winfo_class() in ('Entry', 'TEntry', 'TCombobox'):
            return None
        rows = self.donors()
        if not rows:
            return 'break'
        step = {'Left': -1, 'Right': 1, 'Up': -self.columns, 'Down': self.columns}[event.keysym]
        keys = [record['key'] for record in rows]
        here = keys.index(self.selected['key']) if self.selected and self.selected['key'] in keys else None
        index = 0 if here is None else min(max(here + step, 0), len(rows) - 1)
        if index != here:
            if index // self.per_page != self.page:
                self.page = index // self.per_page
                self.pick(rows[index])
                self.draw()
            else:
                self.pick(rows[index])
        return 'break'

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
        part = (None, 'moustache', 'chin')[max(0, self.beard_part.current())]
        return dict(colour=self.colour_choice(), keep_beard=bool(self.beard.get()), beard_part=part,
                    mirror=bool(self.mirror.get()), no_band=bool(self.no_band.get()))

    def toggle_view(self):
        self.showing_after = not self.showing_after
        self.show()

    def show(self):
        both = self.side_by_side.get() and self.before_photo is not None
        self.toggle.configure(state='disabled' if both or self.before_photo is None else 'normal')
        if self.preview_photo is None:
            return
        if both:
            self.view_before.configure(image=self.small[0], text=self.t('ed_before'))
            self.view.configure(image=self.small[1], text=self.t('ed_after'), width=0, height=0)
            self.view_before.pack(side='left', padx=(0, 4))
            return
        self.view_before.pack_forget()
        photo = self.preview_photo if self.showing_after or self.before_photo is None else self.before_photo
        self.view.configure(image=photo, text='', width=0, height=0)
        self.info.configure(text=self.t('ed_after' if self.showing_after else 'ed_before'))

    def refresh_presets(self, pick=None):
        self.shipped, numbers = {}, {}
        for item in hair_templates.load():
            numbers[item['kind']] = numbers.get(item['kind'], 0) + 1
            label = f"{self.t('hair_cat_' + item['kind'])} {numbers[item['kind']]} · {self.t('hs_tpl_shipped')}"
            self.shipped[label] = item
        names = sorted(hair_presets.load()) + list(self.shipped)
        self.preset_box.configure(values=names)
        if pick in names:
            self.preset_box.set(pick)
        elif self.preset_box.get() not in names:
            self.preset_box.set('')

    def save_preset(self):
        if not self.ready():
            return
        try:
            options = self.options()
            name = hair_presets.save(self.preset_name.get(), self.selected['id'], options['colour'], options['keep_beard'],
                                     mirror=options['mirror'], no_band=options['no_band'],
                                     beard_part=options['beard_part'])
        except hair_presets.PresetError:
            self.info.configure(text=self.t('hs_preset_bad'))
            return
        self.refresh_presets(name)
        self.info.configure(text=self.t('hs_preset_saved', n=name))

    def load_template(self, template):
        """The template's hairstyle, or the most similar one of the user's own; searched in the background."""
        if self.busy:
            return
        own = self.face_dir.name
        records = [r for r in self.records.values()
                   if r.get('compatible') and 'hair_high.fmdl' in r.get('models', []) and r['id'] != own]
        self.busy = True
        self.busy_state(self.t('hs_scanning', a=0, b=max(len(records), 1)), None)

        def work():
            try:
                found = hair_templates.find(template, records, self.ref(), self.cache / 'hair-shapes.json',
                                            lambda done, total: self.queue.put(('template_progress', 0, done, total)))
            except Exception:  # noqa: BLE001 (shown as "nothing found")
                found = (None, False)
            self.queue.put(('template', 0, template, *found))
        threading.Thread(target=work, daemon=True).start()

    def template_done(self, template, record, exact):
        self.busy = False
        self.busy_state('', False)
        if record is None:
            self.info.configure(text=self.t('hs_tpl_none'))
            return
        if exact or template['colour'] is None:     # the original keeps its own colour
            self.colour.configure(values=self.colour_values + [self.t('hs_custom')])
            self.colour.current(0)
        else:
            self.set_custom(template['colour'])
        self.select(record)
        if not exact:
            self.info.configure(text=self.t('hs_tpl_similar', id=record['id']))

    def load_preset(self):
        if self.preset_box.get() in self.shipped:
            self.load_template(self.shipped[self.preset_box.get()])
            return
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
        self.mirror.set(item.get('mirror', False))
        self.no_band.set(item.get('no_band', False))
        self.beard_part.current((None, 'moustache', 'chin').index(item.get('beard_part')))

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
        if self.pending:                        # another style was clicked meanwhile: build that one
            self.pending = False
            self.preview()
            return
        if error is not None:
            self.info.configure(text=self.t('hs_problem', e=error))
            return
        if image is not None:
            self.preview_photo = ImageTk.PhotoImage(image.convert('RGBA'), master=self.win)
            self.before_photo = ImageTk.PhotoImage(before.convert('RGBA'), master=self.win) if before is not None else None
            self.showing_after = True
            if before is not None:
                self.small = [ImageTk.PhotoImage(picture.convert('RGBA').resize((self.picture, self.picture), Image.LANCZOS),
                                                 master=self.win) for picture in (before, image)]
            self.show()
        self.info.configure(text=f"{self.selected['id']} · {self.t('ed_after')}{self.style_note(self.selected)}")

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
