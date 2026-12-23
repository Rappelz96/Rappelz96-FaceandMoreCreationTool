"""Tk dialogs for the existing asset browser and selective pack index."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from collections import Counter
from queue import Empty, SimpleQueue
from threading import Event
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from . import face_packs, quality, asset_catalog
from .editor import write_json
from .ui_style import configure_status_tags


class PackDialog:
    def __init__(self, browser):
        self.browser = browser
        self.t = browser.t
        self.options = dict(face_packs.DEFAULTS, **browser.app.cfg.get('face_packs', {}))
        self.path = browser.preferences.with_name('face-packs.json')
        self.win = tk.Toplevel(browser.frame)
        self.win.title(self.t('pack_title'))
        from .ui_style import apply_window_size
        apply_window_size(self.win, '1280x800', center=True)
        self.stop = Event()
        self.queue = SimpleQueue()
        self.work = ThreadPoolExecutor(max_workers=1)
        self.rows = {}
        self.task = None
        self.win.protocol('WM_DELETE_WINDOW', self.close)
        header = ttk.Frame(self.win, style='Card.TFrame', padding=12)
        header.pack(fill='x', padx=10, pady=(10, 4))
        ttk.Label(header, text=self.t('pack_title'), style='Panel.TLabel', font=('Segoe UI Semibold', 14)).pack(side='left')
        self.active_label = ttk.Label(header, style='Badge.TLabel')
        self.active_label.pack(side='right')
        ttk.Label(self.win, text=self.t('ui_sub_packs'), wraplength=950, justify='left').pack(fill='x', padx=10, pady=(4, 0))
        ttk.Label(self.win, text=self.t('pack_hint'), wraplength=950, justify='left', style='Hint.TLabel').pack(fill='x', padx=10, pady=6)
        filters = ttk.Frame(self.win, padding=(10, 4))
        filters.pack(fill='x')
        self.query = tk.StringVar()
        ttk.Label(filters, text=self.t('pm_search')).pack(side='left')
        ttk.Entry(filters, textvariable=self.query).pack(side='left', padx=4)
        self.search_after = None
        self.query.trace_add('write', self.schedule_display)
        self.filter_labels = {self.t('hair_cat_all'): '', self.t('pack_active'): 'active',
                              self.t('pack_inactive'): 'inactive', self.t('ab_duplicates'): 'duplicate',
                              self.t('ab_issues'): 'error'}
        self.filter = ttk.Combobox(filters, values=list(self.filter_labels), state='readonly')
        self.filter.current(0)
        self.filter.pack(side='left', padx=4)
        self.filter.bind('<<ComboboxSelected>>', lambda _: self.display())
        table = ttk.Frame(self.win)
        table.pack(fill='both', expand=True, padx=10)
        self.tree = ttk.Treeview(table, columns=('status', 'duplicate', 'path'), selectmode='extended')
        for column, key in (('#0', 'pack_title'), ('status', 'pack_status'), ('duplicate', 'ab_duplicates'), ('path', 'faces')):
            self.tree.heading(column, text=self.t(key))
        configure_status_tags(self.tree)
        self.tree.column('#0', width=230)
        self.tree.column('status', width=100)
        self.tree.column('duplicate', width=85)
        self.tree.column('path', width=400)
        vertical = ttk.Scrollbar(table, orient='vertical', command=self.tree.yview)
        scrollbar = ttk.Scrollbar(table, orient='horizontal', command=self.tree.xview)
        self.tree.configure(xscrollcommand=scrollbar.set, yscrollcommand=vertical.set)
        scrollbar.pack(side='bottom', fill='x')
        vertical.pack(side='right', fill='y')
        self.tree.pack(side='left', fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', lambda _: self.summary())
        self.tree.bind('<<TreeviewOpen>>', self.expand_pack)
        self.status = ttk.Label(self.win, style='Status.TLabel')
        self.status.pack(fill='x', padx=8, pady=6)
        from .ui_style import fit_texts
        self.win.after_idle(fit_texts, self.win)
        self.progress_bar = ttk.Progressbar(self.win, mode='determinate', maximum=1)
        self.progress_bar.pack(fill='x', padx=10, pady=(0, 4))
        buttons = ttk.Frame(self.win)
        buttons.pack(fill='x', padx=8, pady=8)
        self.buttons = []
        active_bar = ttk.Frame(self.win, padding=(8, 2))
        active_bar.pack(fill='x')
        for label, action in (('pack_activate_selection','only'), ('pack_deactivate_selection','disable'), ('pack_activate_all','all')):
            button = ttk.Button(active_bar, text=self.t(label), command=lambda mode=action: self.activate_packs(mode))
            button.pack(side='left', padx=3)
            self.buttons.append(button)
        button = ttk.Button(active_bar, text=self.t('pack_scan_now'), command=self.check)
        button.pack(side='right', padx=3)
        self.buttons.append(button)
        for label, mode in (('pack_all', 'all'), ('pack_new', 'new'), ('pack_selected', 'manual')):
            button = ttk.Button(buttons, text=self.t(label), command=lambda m=mode: self.import_mode(m),
                                style='Accent.TButton' if mode == 'new' else 'TButton')
            button.pack(side='left', padx=3)
            self.buttons.append(button)
        ttk.Button(buttons, text=self.t('cancel'), command=self.close).pack(side='right')
        self.ok_button = ttk.Button(buttons, text=self.t('ok'), command=self.accept)
        self.ok_button.pack(side='right', padx=(6, 0))
        self.buttons.append(self.ok_button)
        # the controls keep their place at the bottom; in a low window the table gets smaller instead
        table.pack_forget()
        for widget in (active_bar, buttons, self.progress_bar, self.status):
            options = {key: value for key, value in widget.pack_info().items() if key not in ('in', 'side')}
            widget.pack_forget()
            widget.pack(side='bottom', **options)
        table.pack(fill='both', expand=True, padx=10)
        # show what is stored at once; look at the disk only when that may be out of date
        self.rows = {key: row for key, row in browser.pack_state.items() if row.get('available', True) and 'pack' in row}
        if self.rows:
            self.display()
        if not self.rows or not self.fresh():
            self.check()
        self.poll_id = self.win.after(70, self.poll)
        from .window_memory import remember
        remember(self.win, 'pack_manager')

    def fresh(self):
        """True while the last complete check of the same folders is younger than the scan interval."""
        minutes = face_packs.bounded_integer(self.options.get('scan_minutes'), 5, 1, 60)
        last = self.browser.checked
        return bool(last and last[:2] == (self.browser.roots(), self.options['duplicates'])
                    and time.monotonic() - last[2] < minutes * 60)

    def check(self):
        roots, duplicates = self.browser.roots(), self.options['duplicates']
        self.checking = (roots, duplicates)
        self.submit('inventory', lambda: face_packs.inventory(roots, self.path, duplicates, self.progress,
                                                              self.stop.is_set, self.browser.records))

    def progress(self, i, count):
        self.queue.put(('progress', (i, count)))

    def submit(self, name, function):
        self.task = name
        from .eta import Eta
        self.eta = Eta()
        self.progress_bar.configure(value=0, maximum=1)
        for button in self.buttons:
            button.state(['disabled'])
        def run():
            try:
                self.queue.put((name, function()))
            except Exception as error:
                self.queue.put(('error', str(error)))
        self.work.submit(run)

    def poll(self):
        if self.stop.is_set():
            return
        try:
            while True:
                name, value = self.queue.get_nowait()
                if name == 'progress':
                    self.eta.update(value[0], value[1])
                    rest = self.eta.text(self.t('remaining'))
                    self.status.configure(text=f'{value[0]}/{value[1]}' + (f'  ·  {rest}' if rest else ''))
                    self.progress_bar.configure(maximum=max(1, value[1]), value=value[0])
                    continue
                self.task = None
                self.progress_bar.configure(value=self.progress_bar.cget('maximum'))
                for button in self.buttons:
                    button.state(['!disabled'])
                if name == 'error':
                    self.status.configure(text=value)
                elif name == 'inventory' and value is not None:
                    self.rows = value
                    try:
                        face_packs.save_inventory(self.path, self.rows)
                    except OSError as error:
                        self.status.configure(text=str(error))
                        continue
                    self.browser.pack_state = asset_catalog.read_dict(self.path)
                    self.browser.filter_changed()
                    self.browser.checked = (*self.checking, time.monotonic())
                    self.display()
                    if self.options['auto_import'] and not self.options['confirm']:
                        self.import_mode(self.options['mode'] if self.options['mode'] != 'manual' else 'new', confirm=False)
                elif name == 'import' and value is not None:
                    self.browser.records, _ = value
                    self.browser.loaded = True
                    self.browser.filter_changed()
                    self.browser.pack_state = asset_catalog.read_dict(self.path)
                    self.rows = {key: self.browser.pack_state[key] for key in self.rows if key in self.browser.pack_state}
                    self.display()
                    selected = [value[0][key] for key in getattr(self, 'last_import_keys', ()) if key in value[0]]
                    if selected:
                        show_quality(self.browser, selected)
        except Empty:
            pass
        self.poll_id = self.win.after(70, self.poll)

    def activate_packs(self, mode):
        if self.task:
            return
        roots = self.browser.roots()
        settings = self.browser.app.cfg.setdefault('face_packs', {})
        active = face_packs.active_roots(roots, settings, self.browser.pack_state)
        selection = []
        for item in self.tree.selection():
            parent = self.tree.parent(item)
            pack = self.tree.item(parent or item, 'values')[2]
            if pack not in selection:
                selection.append(pack)
        if mode != 'all' and not selection:
            return
        if mode == 'all':
            settings['active_packs'] = None
        elif mode == 'only':
            settings['active_packs'] = selection
        else:
            settings['active_packs'] = [path for path in active if path not in selection]
        self.browser.app.persist_options()
        self.options.update(settings)
        self.browser.filter_changed()
        self.display()

    def schedule_display(self, *_):
        if self.search_after is not None:
            self.win.after_cancel(self.search_after)
        self.search_after = self.win.after(160, self.display)

    def display(self):
        if self.search_after is not None:
            self.win.after_cancel(self.search_after)
            self.search_after = None
        self.pack_groups = {}
        self.tree.delete(*self.tree.get_children())
        packs = {}
        roots = self.browser.roots()
        settings = self.browser.app.cfg.get('face_packs', {})
        active = set(face_packs.active_roots(roots, settings, self.browser.pack_state))
        counts = Counter(row['pack'] for row in self.rows.values())
        self.active_label.configure(text=self.t('pack_active_count', active=len(active), total=len(face_packs.available_roots(roots, self.rows))))
        selected_filter = self.filter_labels[self.filter.get()]
        query = self.query.get().strip().casefold()
        grouped = {}
        for key, row in self.rows.items():
            grouped.setdefault(row['pack'], []).append((key, row))
        def pack_name(pack):
            path = Path(pack)
            return path.parent.parent.name if path.name.casefold() == 'real' and path.parent.name.casefold() == 'face' else path.name
        duplicate_packs = face_packs.duplicate_packs(self.rows)
        for pack in sorted(grouped, key=lambda value: (pack_name(value).casefold(), value.casefold())):
            enabled = str(Path(pack).resolve()) in active
            if query not in (pack_name(pack) + ' ' + pack).casefold():
                continue
            if selected_filter in ('active', 'inactive') and enabled != (selected_filter == 'active'):
                continue
            group = grouped[pack]
            if selected_filter == 'duplicate' and not any(row.get('duplicate') for _, row in group):
                continue
            has_error = any(row['status'] == 'error' or self.browser.records.get(key, {}).get('issues') for key, row in group)
            if selected_filter == 'error' and not has_error:
                continue
            item = 'pack-' + str(len(packs))
            packs[pack] = item
            name = pack_name(pack)
            self.tree.insert('', 'end', iid=item, text=f'{name} ({counts[pack]})' + (' ⚠' if has_error else ''),
                             values=(self.t('pack_active' if enabled else 'pack_inactive'), '✓' if pack in duplicate_packs else '', pack),
                             tags=('imported' if enabled else 'excluded',))
            self.pack_groups[item] = group
            self.tree.insert(item, 'end', iid=item + '-placeholder', text='…')
        self.summary()

    def expand_pack(self, _event):
        item = self.tree.focus()
        placeholder = item + '-placeholder'
        if not self.tree.exists(placeholder):
            return
        self.tree.delete(placeholder)
        for key, row in sorted(self.pack_groups[item], key=lambda pair: Path(pair[1]['path']).name.casefold()):
            self.tree.insert(item, 'end', iid=key, text=Path(row['path']).name,
                             values=(self.t('pack_new_status' if row['status'] == 'new' else 'pack_' + row['status']),
                                     '✓' if row.get('duplicate') else '', row['path']),
                             tags=(row['status'], 'duplicate' if row.get('duplicate') else ''))

    def chosen(self, mode):
        selection = self.tree.selection()
        packs = [self.tree.item(item, 'values')[2] for item in selection if item.startswith('pack-')]
        keys = face_packs.select(self.rows, mode, selection, packs)
        if self.options['skip']:
            keys = [key for key in keys if self.rows[key]['status'] != 'imported']
        return keys

    def summary(self):
        self.status.configure(text=self.t('pack_summary', packs=len({r['pack'] for r in self.rows.values()}),
                                         total=len(self.rows), known=sum(r['status'] == 'imported' for r in self.rows.values()),
                                         new=sum(r['status'] in ('new', 'updated', 'excluded') for r in self.rows.values()),
                                         selected=len(self.chosen('manual')), duplicates=sum(bool(r.get('duplicate')) for r in self.rows.values()),
                                         errors=sum(r['status'] == 'error' for r in self.rows.values())))

    def import_mode(self, mode, confirm=True):
        chosen = self.chosen(mode)
        if not chosen or self.task:
            return
        if confirm and not messagebox.askyesno(self.t('pack_title'), self.t('pack_confirm', count=len(chosen)), parent=self.win):
            return
        self.last_import_keys = chosen
        from .performance import threads
        workers = min(4, threads(self.browser.app.cfg.get('performance')))
        self.submit('import', lambda: face_packs.import_selected(self.rows, chosen, self.path, self.browser.cache,
                                                                  self.progress, self.stop.is_set, workers))

    def accept(self):
        # Inventory, imports and active-pack selections are persisted by the
        # operation that performs them. The dialog has no pending in-memory
        # edits; never start another scan or write just to acknowledge OK.
        if self.task is not None:
            return
        self.close()

    def close(self):
        self.stop.set()
        if self.search_after is not None:
            self.win.after_cancel(self.search_after)
        self.win.after_cancel(self.poll_id)
        self.work.shutdown(wait=False, cancel_futures=True)
        self.win.destroy()


def show_quality(browser, records):
    win = tk.Toplevel(browser.frame)
    t = browser.t
    win.title(t('quality_title'))
    from .ui_style import fit_geometry
    fit_geometry(win, 800, 560)
    from .window_memory import remember
    remember(win, 'quality_report')
    status = ttk.Label(win, text=t('ab_loading'))
    status.pack(fill='x')
    tree = ttk.Treeview(win, columns=('check', 'detail', 'action', 'file'), show='tree headings')
    for key in ('check', 'detail', 'action', 'file'):
        tree.heading(key, text=t('quality_' + key))
        tree.column(key, width=170)
    configure_status_tags(tree)
    tree.heading('#0', text=t('pack_status'))
    tree.column('#0', width=70)
    tree.pack(fill='both', expand=True)
    scrollbar = ttk.Scrollbar(win, orient='horizontal', command=tree.xview)
    tree.configure(xscrollcommand=scrollbar.set)
    scrollbar.pack(fill='x')
    stop, events = Event(), SimpleQueue()
    from .eta import Eta
    eta = Eta()
    worker = ThreadPoolExecutor(max_workers=1)
    result = []
    roots = browser.roots()
    def run():
        eta.reset()
        try:
            events.put(('result', quality.report(records, roots, lambda i, n: events.put(('progress', (i, n))), stop.is_set)))
        except Exception as error:
            events.put(('error', str(error)))
    def analyze_photo():
        path = filedialog.askopenfilename(parent=win, filetypes=[('Images', '*.png *.jpg *.jpeg *.bmp *.webp'), ('All files', '*.*')])
        if path:
            def task():
                try:
                    findings = quality.analyze_photo(path)
                    from collections import Counter
                    counts = Counter(item['status'] for item in findings)
                    events.put(('result', dict(faces=1, assets=1, problems=counts['ERROR']+counts['WARNING'], passed=counts['OK'], counts=dict(counts), findings=findings, complete=True)))
                except Exception as error:
                    events.put(('error', str(error)))
            worker.submit(task)
    def save():
        if result:
            path = filedialog.asksaveasfilename(parent=win, defaultextension='.json', filetypes=[('JSON', '*.json')])
            if path:
                write_json(Path(path), result[0])
    def close():
        stop.set()
        worker.shutdown(wait=False, cancel_futures=True)
        win.destroy()
    def poll():
        if stop.is_set():
            return
        try:
            while True:
                kind, value = events.get_nowait()
                if kind == 'result':
                    result[:] = [value]
                    tree.delete(*tree.get_children())
                    status.configure(text=t('quality_summary', **value))
                    for entry in value['findings']:
                        tree.insert('', 'end', text=entry['status'], tags=(entry['status'],), values=tuple(entry[k] for k in ('check', 'detail', 'action', 'file')))
                    save_button.state(['!disabled'])
                elif kind == 'progress':
                    eta.update(value[0], value[1])
                    rest = eta.text(t('remaining'))
                    status.configure(text=f'{value[0]}/{value[1]}' + (f'  ·  {rest}' if rest else ''))
                else:
                    status.configure(text=value)
        except Empty:
            pass
        win.after(70, poll)
    def repair():
        from .repair import candidates, restore_missing
        selection = tree.selection()
        if not selection:
            return
        check, detail, _, folder = tree.item(selection[0], 'values')
        if check != 'native' or not detail.startswith('missing texture '):
            messagebox.showinfo(t('quality_title'), t('repair_no_match'), parent=win)
            return
        pack_roots = list(dict.fromkeys([*roots, *(str(Path(record['path']).parent) for record in browser.records.values())]))
        try:
            sources = candidates(folder, pack_roots, detail)
            if not sources:
                messagebox.showinfo(t('quality_title'), t('repair_no_match'), parent=win)
            elif messagebox.askyesno(t('quality_title'), t('repair_confirm', source=sources[0], folder=folder), parent=win):
                path = restore_missing(folder, pack_roots, detail, sources[0], browser.preferences.with_name('repair-history.jsonl'))
                messagebox.showinfo(t('quality_title'), str(path), parent=win)
        except Exception as error:
            messagebox.showerror(t('quality_title'), str(error), parent=win)
    def open_location():
        import os
        selected = tree.selection()
        if selected:
            path = Path(tree.item(selected[0], 'values')[3])
            os.startfile(str(path if path.is_dir() else path.parent))
    tree.bind('<Double-1>', lambda _: open_location())
    save_button = ttk.Button(win, text=t('save'), command=save, state='disabled')
    save_button.pack(side='left', padx=6, pady=6)
    ttk.Button(win, text=t('quality_photo'), command=analyze_photo).pack(side='left', padx=6)
    ttk.Button(win, text=t('repair_missing'), command=repair).pack(side='left', padx=6)
    ttk.Button(win, text=t('cancel'), command=close).pack(side='right', padx=6)
    win.protocol('WM_DELETE_WINDOW', close)
    worker.submit(run)
    win.after(70, poll)


def show_colour_comparison(browser, record):
    from PIL import ImageTk
    from .hairmatch import HAIR_COLOURS
    win = tk.Toplevel(browser.frame)
    t = browser.t
    win.title(t('pack_colour_preview'))
    pane = ttk.Frame(win, padding=8)
    pane.pack(fill='both', expand=True)
    labels = [ttk.Label(pane, text=t(key), compound='top') for key in ('pack_before', 'pack_after')]
    for index, label in enumerate(labels):
        label.grid(row=0, column=index, padx=4)
    choices = list(HAIR_COLOURS)
    preferences = browser.state.get(record['key'], {})
    beard_only = browser.mode == 'beard' and bool(record.get('beard_only_textures'))
    preset_key = 'beard_colour_preset' if beard_only else 'colour_preset'
    selected = tk.StringVar(value=preferences.get(preset_key, choices[0]))
    box = ttk.Combobox(pane, values=choices, textvariable=selected, state='readonly')
    box.grid(row=1, column=0, sticky='ew')
    status = ttk.Label(pane)
    status.grid(row=2, column=0, columnspan=2)
    worker = ThreadPoolExecutor(max_workers=1)
    results = SimpleQueue()
    stop = Event()
    def render():
        colour = selected.get()
        status.configure(text=t('ab_loading'))
        def task():
            try:
                results.put((colour, asset_catalog.colour_comparison(record, HAIR_COLOURS[colour], beard_only=beard_only), None))
            except Exception as error:
                results.put((colour, None, str(error)))
        worker.submit(task)
    def poll():
        if stop.is_set():
            return
        try:
            while True:
                colour, images, error = results.get_nowait()
                if colour != selected.get():
                    continue
                status.configure(text=error or '')
                if images:
                    for label, image in zip(labels, images):
                        label.image = ImageTk.PhotoImage(image, master=win)
                        label.configure(image=label.image)
        except Empty:
            pass
        win.after(70, poll)
    def save():
        state = asset_catalog.read_dict(browser.preferences)
        state.setdefault(record['key'], {})[preset_key] = selected.get()
        browser.preferences.parent.mkdir(parents=True, exist_ok=True)
        write_json(browser.preferences, state)
        browser.state = state
        status.configure(text=t('saved'))
    def close():
        stop.set()
        worker.shutdown(wait=False, cancel_futures=True)
        win.destroy()
    ttk.Button(pane, text=t('pack_save_preset'), command=save).grid(row=1, column=1, sticky='ew')
    box.bind('<<ComboboxSelected>>', lambda _: render())
    win.protocol('WM_DELETE_WINDOW', close)
    render()
    win.after(70, poll)
