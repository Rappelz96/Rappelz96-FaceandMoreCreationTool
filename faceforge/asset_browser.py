"""Paginated asset browser, using the existing donor fields and Tk theme."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import os
from queue import Empty, SimpleQueue
from threading import Event
import tkinter as tk
from tkinter import ttk

from PIL import ImageTk

from . import hair_same, hair_why
from .hair_studio import usable
from . import asset_catalog as catalog
from .editor import write_json

PAGE = 12
# categories only the user assigns (there is no automatic recognition for them)
STYLE_TYPES = ('crew_cut', 'french_crop', 'textured_crop', 'middle_part', 'side_part', 'undercut', 'fade',
               'high_fade', 'low_fade', 'mullet', 'slick_back', 'curly', 'wavy')
HAIR_TYPES = ('short', 'medium', 'long', 'high_volume', 'ponytail_bun', 'buzz', 'bald', 'beard') + STYLE_TYPES
COLOURS = ('dark', 'brown', 'light', 'red', 'grey')


class AssetBrowser:
    def __init__(self, app, frame, notebook, photo_tab, root):
        self.app, self.frame = app, frame
        self.notebook, self.photo_tab = notebook, photo_tab
        self.preferences = Path(root) / 'Data' / 'asset-library.json'
        self.cache = Path(root) / 'cache' / 'asset-library'
        self.state = catalog.read_dict(self.preferences)
        self.records = catalog.read_dict(self.cache / 'index.json')
        self.pack_state = catalog.read_dict(self.preferences.with_name('face-packs.json'))
        self.notified_packs = {}
        self.detect_after = None
        self.available, self.same = [], {}
        self.selected = None
        self.page = self.generation = self.detail_generation = 0
        self.loaded, self.scanning = bool(self.records), False
        self.detecting = False
        self.last_roots = self.roots()
        self.detected_roots = None
        self.seen_packs = None      # the rows of the last background check that was taken over
        self.checked = None   # (roots, duplicates, time) of the pack dialog's last complete check
        self.stop = Event()
        self.events = SimpleQueue()
        self.work = ThreadPoolExecutor(max_workers=1, thread_name_prefix='FaceForge asset browser')
        self.pictures = []
        self.drag = None
        self.query = tk.StringVar()
        self.category = tk.StringVar()
        self.colour = tk.StringVar()
        self.scope = tk.StringVar()
        self.order = tk.StringVar()
        self.tag = tk.StringVar()
        self.page_jobs = []
        self.detail_job = None
        self.mode = 'face'
        self.t = app.t
        self.create()
        frame.bind('<Destroy>', self.close, add='+')
        notebook.bind('<<NotebookTabChanged>>', self.activate, add='+')
        frame.after(70, self.poll)
        self.schedule_detection()

    def close(self, event):
        if event.widget is self.frame:
            if getattr(self, 'pack_dialog', None) and self.pack_dialog.win.winfo_exists():
                self.pack_dialog.close()
            self.stop.set()
            if self.detect_after is not None:
                self.frame.after_cancel(self.detect_after)
            self.work.shutdown(wait=False, cancel_futures=True)

    def activate(self, _event):
        if self.stop.is_set() or self.notebook.select() != str(self.frame):
            return
        roots = self.roots()
        if not self.scanning and self.detected_roots != roots:
            self.detect_packs()

    def schedule_detection(self):
        from .face_packs import bounded_integer
        if self.detect_after is not None:
            self.frame.after_cancel(self.detect_after)
            self.detect_after = None
        settings = self.app.cfg.get('face_packs', {})
        if not self.stop.is_set() and settings.get('detect', True) and self.app.cfg.get('performance', {}).get('background', True):
            delay = bounded_integer(settings.get('scan_minutes'), 5, 1, 60) * 60000
            self.detect_after = self.frame.after(delay, self.periodic_detection)

    def periodic_detection(self):
        self.detect_after = None
        self.detect_packs()
        self.schedule_detection()

    def detect_packs(self, trigger=None):
        from .face_packs import DEFAULTS, inventory
        settings = dict(DEFAULTS, **self.app.cfg.get('face_packs', {}))
        dialog = getattr(self, 'pack_dialog', None)
        if (dialog and dialog.win.winfo_exists() or self.detecting or self.scanning or self.stop.is_set() or not settings['detect']
                or not self.app.cfg.get('performance', {}).get('background', True)
                or trigger and not settings[trigger]):
            return
        roots = self.roots()
        if not roots:
            return
        self.detecting = True
        self.last_roots = self.detected_roots = roots
        def run():
            try:
                rows = inventory(roots, self.preferences.with_name('face-packs.json'),
                                 None if settings['duplicates'] else False,
                                 cancelled=self.stop.is_set, indexed=self.records)
                self.events.put(('discovered', (rows, settings)))
            except Exception as error:
                self.events.put(('discovery_error', str(error)))
        self.work.submit(run)

    def link_library(self):
        """Add a hairstyle library of the user's own as face folders; its files stay where they are."""
        from tkinter import filedialog, messagebox
        from .face_packs import library_roots
        folder = filedialog.askdirectory(title=self.t('ab_link'), parent=self.frame)
        if not folder:
            return
        found = library_roots(folder)
        if not found:
            messagebox.showinfo(self.t('ab_link'), self.t('ab_link_none'), parent=self.frame)
            return
        current = list(self.roots())
        known = {os.path.normcase(os.path.abspath(path)) for path in current}
        added = [path for path in found if os.path.normcase(path) not in known]
        if added:
            self.app.faces_box.delete('1.0', 'end')
            self.app.faces_box.insert('1.0', '\n'.join(current + added))
            settings = self.app.cfg.get('face_packs', {})
            if isinstance(settings.get('active_packs'), list):      # a hand-picked list would leave it out
                settings['active_packs'] = settings['active_packs'] + added
            self.app.persist_options()
        messagebox.showinfo(self.t('ab_link'), self.t('ab_link_done', p=', '.join(found)), parent=self.frame)
        self.refresh()

    def open_packs(self):
        from .pack_ui import PackDialog
        if getattr(self, 'pack_dialog', None) and self.pack_dialog.win.winfo_exists():
            self.pack_dialog.win.lift()
        else:
            self.pack_dialog = PackDialog(self)

    def quality_report(self):
        from .pack_ui import show_quality
        show_quality(self, [self.selected] if self.selected else self.active_records())

    def roots(self):
        return tuple(line.strip() for line in self.app.faces_box.get('1.0', 'end').splitlines() if line.strip())

    def active_roots(self):
        from .face_packs import active_roots
        return active_roots(self.roots(), self.app.cfg.get('face_packs', {}), self.pack_state)

    def active_records(self):
        from .face_packs import active_record
        roots = {os.path.normcase(os.path.abspath(path)) for path in self.active_roots()}
        return [record for record in self.records.values() if active_record(record, roots)]

    def dropdown(self, parent, label, variable, values):
        ttk.Label(parent, text=self.t(label), style='Panel.TLabel').pack(anchor='w', pady=(6, 0))
        box = ttk.Combobox(parent, textvariable=variable, values=values, state='readonly', width=19)
        box.pack(fill='x')
        box.bind('<<ComboboxSelected>>', self.filter_changed)
        box.current(0)
        return box

    def create(self):
        left = ttk.Frame(self.frame, padding=10, style='Card.TFrame')
        left.pack(side='left', anchor='n', fill='y')
        self.mode_buttons = {}
        for mode, key in (('face', 'ab_faces'), ('hair', 'ab_hair'), ('beard', 'ab_beard')):
            button = ttk.Button(left, text=self.t(key), command=lambda selected=mode: self.switch(selected))
            button.pack(fill='x', pady=(3, 0))
            self.mode_buttons[mode] = button
        ttk.Separator(left).pack(fill='x', pady=8)
        ttk.Button(left, text=self.t('pack_title'), command=self.open_packs).pack(fill='x', pady=(4, 0))
        ttk.Button(left, text=self.t('quality_title'), command=self.quality_report).pack(fill='x', pady=(4, 0))
        ttk.Button(left, text=self.t('ab_link'), command=self.link_library).pack(fill='x', pady=(4, 0))
        ttk.Label(left, text=self.t('pm_search'), style='Panel.TLabel').pack(anchor='w', pady=(10, 0))
        ttk.Entry(left, textvariable=self.query, width=20).pack(fill='x')
        self.query.trace_add('write', self.filter_changed)
        self.scopes = dict(zip(map(self.t, ('hair_cat_all', 'pm_favorite', 'ab_recent', 'ab_issues', 'ab_duplicates', 'hair_unused')),
                               ('', 'favorite', 'recent', 'issues', 'duplicate', 'unused')))
        self.dropdown(left, 'ab_filter', self.scope, list(self.scopes))
        self.category_box = self.dropdown(left, 'pm_category', self.category, [self.t('hair_cat_all')])
        self.colour_names = {self.t('hair_cat_all'): '', **{self.t('ab_' + key): key for key in COLOURS}}
        self.colour_box = self.dropdown(left, 'colour', self.colour, list(self.colour_names))
        self.orders = dict(zip(map(self.t, ('ab_id', 'ab_id_reverse', 'ab_recent', 'pm_newest')),
                               ('id', 'reverse', 'recent', 'newest')))
        self.orders['\u2605 ' + self.t('pm_favorite')] = 'favorite'
        self.dropdown(left, 'ab_sort', self.order, list(self.orders))
        self.rebuild_button = ttk.Button(left, text=self.t('ab_rebuild'), command=lambda: self.refresh(True))
        self.rebuild_button.pack(fill='x', pady=(12, 0))
        ttk.Label(left, text=self.t('ab_drag_hint'), style='CardHint.TLabel', wraplength=170,
                  justify='left').pack(anchor='w', pady=(8, 0))

        right = ttk.Frame(self.frame, padding=10, width=260, style='Card.TFrame')
        right.pack(side='right', fill='y')
        right.pack_propagate(False)
        self.large = ttk.Label(right, anchor='center', style='Panel.TLabel')
        self.large.pack(fill='x')
        self.summary = ttk.Label(right, wraplength=230, justify='left', style='Panel.TLabel')
        self.summary.pack(fill='x', pady=4)
        self.details = tk.Text(right, height=8, width=26, wrap='word', state='disabled',
                               background=ttk.Style(right).lookup('TEntry', 'fieldbackground') or right.winfo_toplevel().cget('background'),
                               foreground=ttk.Style(right).lookup('TLabel', 'foreground') or '#101114')
        self.details.pack(fill='both', expand=True)
        self.use_button = ttk.Button(right, command=self.use, style='Accent.TButton')
        self.use_button.pack(fill='x', pady=(4, 0))
        self.viewer_button = ttk.Button(right, text='3D · ' + self.t('preview'), command=self.open_workspace)
        self.viewer_button.pack(fill='x', pady=(4, 0))
        self.favorite_button = ttk.Button(right, text=self.t('pm_favorite'), command=self.favorite)
        self.favorite_button.pack(fill='x', pady=(4, 0))
        ttk.Label(right, text=self.t('hair_cat_own'), style='Panel.TLabel').pack(anchor='w', pady=(4, 0))
        entry = ttk.Entry(right, textvariable=self.tag)
        entry.pack(fill='x')
        entry.bind('<Return>', lambda _event: self.save_category())
        ttk.Button(right, text=self.t('ab_save_category'), command=self.save_category).pack(fill='x')
        ttk.Button(right, text=self.t('pack_colour_preview'), command=self.compare_colour).pack(fill='x', pady=(4, 0))
        self.status = ttk.Label(self.frame, wraplength=360)
        self.status.pack(side='bottom', fill='x')
        self.navigation = ttk.Frame(self.frame)
        self.navigation.pack(side='bottom', fill='x')
        ttk.Button(self.navigation, text='‹', command=lambda: self.move(-1)).pack(side='left')
        self.position = ttk.Label(self.navigation, anchor='center')
        self.position.pack(side='left', expand=True)
        ttk.Button(self.navigation, text='›', command=lambda: self.move(1)).pack(side='right')
        self.grid = ttk.Frame(self.frame, padding=4)
        self.grid.pack(fill='both', expand=True)
        for column in range(3):
            self.grid.columnconfigure(column, weight=1, uniform='asset')
        self.switch('face')

    def switch(self, mode):
        self.mode = mode
        for key, button in self.mode_buttons.items():
            button.configure(style='Accent.TButton' if key == mode else 'TButton')
        self.colour_box.current(0)
        self.colour_box.configure(state='readonly' if mode in ('hair', 'beard') else 'disabled')
        self.categories()
        self.select(None)
        self.filter_changed()

    def categories(self):
        current = getattr(self, 'category_names', {}).get(self.category.get(), '')
        self.category_names = {self.t('hair_cat_all'): ''}
        if self.mode in ('hair', 'beard'):
            self.category_names.update({self.t('ab_beard' if k == 'beard' else 'hair_cat_' + k): k
                                        for k in HAIR_TYPES})
        for value in self.state.values():
            if (tag := value.get('category')) and tag not in self.category_names.values():
                self.category_names.setdefault(self.t('hair_cat_' + tag) if tag in STYLE_TYPES else tag, tag)
        if self.records:                               # how many faces each category holds
            rows = list(self.records.values())
            self.category_names = {
                (f"{name} ({sum(catalog.matches(r, '', self.mode, key, '', self.state) for r in rows)})" if key else name): key
                for name, key in self.category_names.items()}
        self.category_box.configure(values=list(self.category_names))
        self.category.set(next((n for n, k in self.category_names.items() if k == current),
                               next(iter(self.category_names))))

    def refresh(self, rebuild=False):
        if self.scanning:
            return
        self.scanning = True
        from .eta import Eta
        self.scan_eta = Eta()
        self.last_roots = self.roots()
        self.rebuild_button.state(['disabled'])
        self.status.configure(text=self.t('ab_loading'))
        self.app.background_progress('library', self.t('ab_loading'))
        self.cancel_page()
        def run():
            try:
                selected = [Path(record['path']) for record in self.records.values()] if rebuild else None
                from .performance import threads
                workers = threads(self.app.cfg.get('performance'))     # scan() takes at most 8
                value = catalog.scan(self.last_roots, self.cache, rebuild,
                                     lambda i, n: self.events.put(('progress', (i, n))), self.stop.is_set, selected=selected, workers=workers)
                self.events.put(('scan', value))
            except Exception as error:
                self.events.put(('error', str(error)))
        self.work.submit(run)

    def poll(self):
        if self.stop.is_set():
            return
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == 'discovered':
                    self.detecting = False
                    rows, settings = value
                    if rows is not None and rows != self.seen_packs:   # nothing changed: nothing to redo
                        from .face_packs import save_inventory
                        dialog = getattr(self, 'pack_dialog', None)
                        if not dialog or not dialog.win.winfo_exists():
                            try:
                                save_inventory(self.preferences.with_name('face-packs.json'), rows)
                            except OSError as error:
                                self.status.configure(text=str(error))
                                continue
                            self.pack_state = catalog.read_dict(self.preferences.with_name('face-packs.json'))
                            self.seen_packs = rows
                            self.filter_changed()
                            new = False
                            for key, row in rows.items():
                                if row['status'] not in ('new', 'updated'):
                                    continue
                                signature = hash(repr(row.get('files', [])))
                                if self.notified_packs.get(key) != signature:
                                    new = True
                                    self.notified_packs[key] = signature
                            if new:
                                self.checked = None
                            if new and (settings['notify'] or settings['auto_import']):
                                self.open_packs()
                    continue
                if kind == 'discovery_error':
                    self.detecting = False
                    self.status.configure(text=value)
                    continue
                if kind in ('scan', 'error'):
                    self.scanning = False
                    self.app.background_done('library')
                    self.rebuild_button.state(['!disabled'])
                    if kind == 'scan' and value is not None:
                        self.loaded = True
                        self.records, unavailable = value
                        self.categories()
                        self.status.configure(text=self.t('ab_unavailable') + '\n' + '\n'.join(unavailable)
                                              if unavailable else '')
                        self.select(None)
                        self.filter_changed()
                    elif kind == 'error':
                        self.status.configure(text=self.t('ab_error') + ' ' + value)
                elif kind == 'progress':
                    self.scan_eta.update(value[0], value[1])
                    self.app.background_progress('library', self.t('ab_loading'), *value)
                    rest = self.scan_eta.text(self.t('remaining'))
                    self.status.configure(text=f"{self.t('ab_loading')} {value[0]}/{value[1]}"
                                               + (f'  ·  {rest}' if rest else ''))
                else:
                    generation, widget, image = value
                    expected = self.generation if kind == 'page' else self.detail_generation
                    if generation == expected and image is not None and widget.winfo_exists():
                        photo = ImageTk.PhotoImage(image, master=widget)
                        widget.configure(image=photo, compound='top')
                        widget.asset_image = photo
        except Empty:
            pass
        self.frame.after(70, self.poll)

    def filtered(self):
        scope = self.scopes.get(self.scope.get())
        order = self.orders.get(self.order.get())
        def accepts(record):
            preference = self.state.get(record['key'], {})
            if scope == 'unused':
                return not usable(record)
            return (not scope or (record.get(scope) if scope in ('issues', 'duplicate') else preference.get(scope)))
        records = [record for record in self.active_records() if accepts(record) and catalog.matches(
            record, self.query.get().strip(), 'face' if scope == 'unused' else self.mode, self.category_names.get(self.category.get()),
            self.colour_names.get(self.colour.get()), self.state)]
        def sort_key(record):
            if order == 'recent':
                return self.state.get(record['key'], {}).get('recent', '')
            if order == 'newest':
                return max((file[2] for file in record['files']), default=0)
            return (not record['id'].isdecimal(), int(record['id']) if record['id'].isdecimal() else record['id'])
        found = sorted(records, key=sort_key, reverse=order in ('reverse', 'recent', 'newest'))
        if order == 'favorite':             # favourites first, both halves by ID
            found.sort(key=lambda record: not self.state.get(record['key'], {}).get('favorite'))
        self.same = {}
        if self.mode in ('hair', 'beard') and scope not in ('issues', 'duplicate', 'unused'):     # those lists show every face
            chosen = (self.selected['key'],) if self.selected else ()
            found, self.same = hair_same.collapse(found, self.state, keep=chosen)
        return found

    def filter_changed(self, *_):
        self.available = self.filtered()
        self.page = 0
        self.draw()
        if self.mode in ('hair', 'beard') and self.selected not in self.available:
            self.select(self.available[0] if self.available else None)

    def move(self, offset):
        limit = max(0, (len(self.available) - 1) // PAGE)
        self.page = min(limit, max(0, self.page + offset))
        self.draw()

    def cancel_page(self):
        self.generation += 1
        for future in self.page_jobs:
            future.cancel()
        self.page_jobs.clear()

    def draw(self):
        self.cancel_page()
        for widget in self.grid.winfo_children():
            widget.destroy()
        limit = max(1, (len(self.available) + PAGE - 1) // PAGE)
        self.position.configure(text=f'{self.page + 1}/{limit} · {len(self.available)}')
        if not self.available:
            empty = ttk.Frame(self.grid, style='Card.TFrame', padding=20)
            empty.grid(row=0, column=0, columnspan=3, sticky='nsew', padx=4, pady=8)
            key = 'ab_empty_index' if not self.records else 'ab_empty_active' if not self.active_records() else 'ab_empty_filter'
            ttk.Label(empty, text=self.t(key), style='Panel.TLabel', wraplength=460, justify='left').pack(fill='x')
            if key != 'ab_empty_filter':
                ttk.Button(empty, text=self.t('pack_title'), style='Accent.TButton', command=self.open_packs).pack(anchor='w', pady=(12, 0))
            return
        for index, record in enumerate(self.available[self.page * PAGE:(self.page + 1) * PAGE]):
            favorite = self.state.get(record['key'], {}).get('favorite')
            mark = ('★ ' if favorite else '') + ('⚠ ' if record['issues'] or record['duplicate'] else '')
            extra = f" +{len(self.same[record['key']])}" if record['key'] in self.same else ''
            button = ttk.Button(self.grid, text=mark + record['id'] + extra, width=11 if extra else 9,
                                style='TileSelected.TButton' if self.selected == record else 'Tile.TButton',
                                command=lambda r=record: self.select(r))
            button.asset_key = record['key']
            self.bind_tile(button, record)
            button.grid(row=index // 3, column=index % 3, sticky='nsew', padx=2, pady=2)
            if not self.scanning:
                self.page_jobs.append(self.request_preview(record, 63, button, 'page', self.generation))

    def bind_tile(self, button, record):
        """Right click: favourite.  Drag onto the preview, "use" or the Face Editor entry: use it."""
        button.bind('<ButtonPress-3>', lambda _: (self.select(record), self.favorite()))
        button.bind('<ButtonPress-1>', lambda e: setattr(self, 'drag', (record, e.x_root, e.y_root, False)), add='+')
        button.bind('<B1-Motion>', self.drag_move, add='+')
        button.bind('<ButtonRelease-1>', self.drag_end, add='+')

    def drag_move(self, event):
        if not self.drag:
            return
        record, x, y, moving = self.drag
        if moving or abs(event.x_root - x) + abs(event.y_root - y) > 10:
            self.drag = (record, x, y, True)
            event.widget.configure(cursor='hand2')
            self.status.configure(text=f"{record['id']}  \u2192  {self.t('ab_use_' + self.mode)}")

    def drop_targets(self):
        sidebar = getattr(self.app, 'sidebar', None)
        return [self.large, self.use_button] + ([sidebar.buttons['editor']] if sidebar else [])

    def drag_end(self, event):
        drag, self.drag = self.drag, None
        if not drag or not drag[3]:
            return
        event.widget.configure(cursor='')
        self.status.configure(text='')
        if self.frame.winfo_containing(event.x_root, event.y_root) in self.drop_targets():
            self.select(drag[0])
            self.use()

    def request_preview(self, record, size, widget, kind, generation):
        mode = self.mode
        def run():
            limit = self.app.cfg.get('performance', {}).get('cache_mb', 256)
            image = catalog.donor_thumbnail(record['path'], size, self.cache, limit)
            if image is None:
                image = catalog.preview(record, mode, size, self.cache, limit)
            self.events.put((kind, (generation, widget, image)))
        return self.work.submit(run)

    def select(self, record):
        self.selected = record
        workspace = getattr(self, 'workspace', None)
        if record and workspace and not workspace.closed:
            workspace.set_folder(record['path'])
        for button in self.grid.winfo_children():
            if hasattr(button, 'asset_key'):
                button.configure(style='TileSelected.TButton' if record and button.asset_key == record['key'] else 'Tile.TButton')
        self.detail_generation += 1
        if self.detail_job:
            self.detail_job.cancel()
        self.large.configure(image='')
        self.large.asset_image = None
        preference = self.state.get(record['key'], {}) if record else {}
        own = preference.get('category', '')
        self.tag.set(self.t('hair_cat_' + own) if own in STYLE_TYPES else own)
        self.use_button.configure(text=self.t('ab_use_' + self.mode))
        can_use = bool(record and 'face_high.fmdl' in record['models'] and
                       (self.mode == 'face' or record.get('compatible')))
        self.use_button.state(['!disabled' if can_use else 'disabled'])
        self.favorite_button.state(['!disabled' if record else 'disabled'])
        self.viewer_button.state(['!disabled' if record else 'disabled'])
        self.favorite_button.configure(text=('★ ' if preference.get('favorite') else '☆ ') + self.t('pm_favorite'))
        also = self.same.get(record['key']) if record else None
        why = None
        if record and (self.mode != 'face' or self.scopes.get(self.scope.get()) == 'unused'):
            why = hair_why.reason(record)
        self.summary.configure(text=(f"{record['id']}\n{record['path']}" if record else '')
                                    + (f"\n{self.t('hair_same', ids=', '.join(also))}" if also else '')
                                    + (f"\n{self.t('hair_unused')}: {self.t(why[0], **why[1])}" if why else ''))
        self.details.configure(state='normal')
        self.details.delete('1.0', 'end')
        if record:
            labels = [self.t('ab_beard' if k == 'beard' else 'hair_cat_' + k) for k in record['types']]
            colour = catalog.hair_colour(record.get('beard_colour') if self.mode == 'beard' else record['colour'])
            if colour:
                labels.append(self.t('ab_' + colour))
            if record['duplicate']:
                labels.append(self.t('ab_duplicates'))
            if record['issues']:
                labels.append(self.t('ab_issues'))
            lines = [*labels, *record['issues'], *record['models'],
                     *(f'{name} · {length:,} B' for name, length, _ in record['files'])]
            self.details.insert('end', '\n'.join(lines))
            if not self.scanning:
                self.detail_job = self.request_preview(record, 208, self.large, 'detail', self.detail_generation)
        self.details.configure(state='disabled')

    def open_workspace(self):
        if self.selected:
            from .workspace import Workspace
            workspace = getattr(self, 'workspace', None)
            if workspace and not workspace.closed:
                workspace.set_folder(self.selected['path'])
                workspace.win.lift()
            else:
                self.workspace = Workspace(self.frame, self.t, self.selected['path'])

    def record_preference(self, values):
        if not self.selected:
            return False
        key = self.selected['key']
        try:
            # Merge the selected fields with the latest document on disk.
            state = catalog.read_dict(self.preferences)
            state.setdefault(key, {}).update(values)
            self.preferences.parent.mkdir(parents=True, exist_ok=True)
            write_json(self.preferences, state)
            self.state = state
            return True
        except OSError as error:
            self.status.configure(text=self.t('ab_error') + ' ' + str(error))
            return False

    def favorite(self):
        if self.selected:
            current = self.state.get(self.selected['key'], {}).get('favorite')
            if self.record_preference({'favorite': not current}):
                self.select(self.selected)
                self.filter_changed()

    def save_category(self):
        text = self.tag.get().strip()[:80]
        key = next((k for k in STYLE_TYPES if self.t('hair_cat_' + k).casefold() == text.casefold()), text)
        if self.record_preference({'category': key}):
            self.categories()
            self.filter_changed()

    def compare_colour(self):
        if not self.selected or not (self.selected.get('colour') or self.selected.get('beard_colour')):
            return
        from .pack_ui import show_colour_comparison
        show_colour_comparison(self, self.selected)

    def use(self):
        record = self.selected
        if not record or self.use_button.instate(['disabled']):
            return
        if not (Path(record['path']) / '#Win/face.fpk').is_file():
            self.status.configure(text=self.t('ab_unavailable'))
            return
        self.record_preference({'recent': datetime.now(timezone.utc).isoformat()})
        target = self.app.base_var if self.mode == 'face' else self.app.hair_var
        value = 'bald' if self.mode in ('hair', 'beard') and 'hair_high.fmdl' not in record['models'] else record['path']
        target.set(value)
        preset = self.state.get(record['key'], {}).get('colour_preset')
        if preset and self.mode in ('hair', 'beard'):
            from .hairmatch import HAIR_COLOURS
            if preset in HAIR_COLOURS:
                # The existing form accepts translated preset labels.
                self.app.set_hair_colour(preset)
        if self.mode == 'beard':
            beard = self.state.get(record['key'], {}).get('beard_colour_preset')
            if beard and record.get('beard_only_textures'):
                self.app.set_beard_colour(beard)
            from tkinter import messagebox
            messagebox.showinfo(self.t('ab_beard'), self.t('pack_beard_combined'), parent=self.frame)
        self.notebook.select(self.photo_tab)
