"""Tk integration for FaceForge project storage and background autosave."""
import hashlib
import os
from pathlib import Path
import threading
import time
import uuid
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from PIL import ImageTk

from .project_faces import adopt, copy_photo, rebase_info, sync, thumbnail
from .projects import Project, compare, local_path
from .teams import export_team, import_team


class ProjectManager:
    def __init__(self, app, default):
        self.app, self.default = app, Path(default)
        self.active = None
        self.item = None
        self.state = {}
        self.busy = False
        self.pending = False
        self.next_save = 0
        self.last_version = None
        self.rows = {}
        self.item_paths = {}
        self.frame = None
        self.message = ''
        self.app.root.after(500, self.tick)
        self.app.root.bind('<Destroy>', self.on_destroy, add='+')

    def on_destroy(self, event):
        if event.widget is self.app.root and self.active:
            self.active.release()

    @property
    def t(self):
        return self.app.t

    def build(self, frame):
        self.frame = frame
        self.query = tk.StringVar()
        self.status = tk.StringVar(value=self.message)
        self.filters = ('pm_recent', 'pm_newest', 'pm_favorite', 'pm_completed', 'pm_active')
        self.filter = tk.StringVar(value=self.t(self.filters[0]))
        top = ttk.Frame(frame, padding=8)
        top.pack(fill='x')
        for label, fn in (('pm_new', self.create), ('pm_open', self.open_selected),
                          ('save', self.save_active), ('pm_import', self.import_project)):
            ttk.Button(top, text=self.t(label), command=fn).pack(side='left', padx=3)
        menu_button = ttk.Menubutton(top, text=self.t('pm_actions'))
        menu_button.pack(side='left', padx=3)
        menu = tk.Menu(menu_button, tearoff=False)
        menu_button.configure(menu=menu)
        for label, fn in (('pm_edit', self.edit), ('pm_duplicate', self.duplicate), ('pm_delete', self.delete),
                          ('pm_folder', self.folder), ('add_files', self.add_photo), ('pm_export', self.export), ('pm_versions', self.history),
                          ('team_import', self.import_team), ('team_export', self.export_team),
                          ('pm_check', self.check), ('pm_repair', self.repair), ('pm_settings', self.settings)):
            menu.add_command(label=self.t(label), command=fn)
        filters = ttk.Frame(frame, padding=(8, 0, 8, 6))
        filters.pack(fill='x')
        ttk.Label(filters, text=self.t('pm_search')).pack(side='left')
        ttk.Entry(filters, textvariable=self.query, width=24).pack(side='left', padx=6)
        ttk.Combobox(filters, textvariable=self.filter, state='readonly', width=22,
                     values=[self.t(key) for key in self.filters]).pack(side='left')
        panes = ttk.PanedWindow(frame, orient='horizontal')
        panes.pack(fill='both', expand=True, padx=8)
        table = ttk.Frame(panes)
        panes.add(table, weight=3)
        self.tree = ttk.Treeview(table, columns=('name', 'modified', 'state'), show='headings',
                                 height=2, selectmode='extended')
        for column, key, width in (('name', 'pm_title', 170), ('modified', 'pm_recent', 135),
                                   ('state', 'col_status', 85)):
            self.tree.heading(column, text=self.t(key))
            self.tree.column(column, width=width, minwidth=60)
        scroll = ttk.Scrollbar(table, orient='vertical', command=self.tree.yview)
        scroll.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(fill='both', expand=True)
        detail = ttk.Frame(panes, padding=8)
        panes.add(detail, weight=1)
        self.image = ttk.Label(detail, anchor='center')
        self.image.pack(fill='x')
        self.details = ttk.Label(detail, wraplength=230, justify='left')
        self.details.pack(fill='x', pady=4)
        self.tree.bind('<<TreeviewSelect>>', self.show_selected)
        self.tree.bind('<Double-1>', lambda _: self.open_selected())
        self.query.trace_add('write', lambda *_: self.populate())
        self.filter.trace_add('write', lambda *_: self.populate())
        ttk.Label(frame, textvariable=self.status, style='Hint.TLabel').pack(anchor='w', padx=8, pady=5)
        self.populate()
        frame.bind('<Map>', lambda _: self.refresh() if not self.busy else None)

    def set_status(self, key):
        self.message = self.t(key)
        if self.frame and self.frame.winfo_exists():
            self.status.set(self.message)

    def roots(self):
        return list(dict.fromkeys([self.default, *(Path(path) for path in self.app.cfg.get('project_roots', []))]))

    def register(self, root):
        roots = self.app.cfg.setdefault('project_roots', [])
        value = str(Path(root).resolve())
        if value not in roots:
            roots.append(value)
            self.app.persist_options()

    def failure(self, error, notify=True):
        self.app.log(f"{self.t('pm_error')} {error}")
        self.set_status('pm_error')
        if notify:
            messagebox.showerror(self.t('pm_projects'), f"{self.t('pm_error')}\n\n{error}", parent=self.app.root)

    def submit(self, fn, done=None, *, status='working', notify=True, on_error=None):
        if self.busy:
            return False
        self.busy = True
        if status:
            self.set_status(status)
            self.app.begin_activity('project', status)

        def finish(result=None, error=None):
            self.busy = False
            if status:
                self.app.end_activity('project', error is None)
            if error is not None:
                if on_error:
                    on_error()
                self.failure(error, notify=notify)
            elif done:
                try:
                    done(result)
                except Exception as exc:
                    self.failure(exc, notify=notify)

        def worker():
            try:
                result = fn()
            except Exception as exc:
                self.app.q.put(('call', lambda error=exc: finish(error=error)))
            else:
                self.app.q.put(('call', lambda: finish(result)))
        threading.Thread(target=worker, daemon=True).start()
        return True

    def refresh(self):
        roots = self.roots()

        def scan():
            result = {}
            for root in roots:
                if root.is_dir():
                    for path in root.iterdir():
                        manifest = path / 'project.json'
                        if not path.name.startswith('.') and manifest.is_file():
                            project = Project(path)
                            try:
                                data = project.read()
                            except (OSError, ValueError, KeyError) as error:
                                data = {'name': path.name, 'modified': '', 'created': '', 'error': str(error)}
                            result[str(path.resolve())] = project, data
            return result
        self.submit(scan, self.refreshed, status=None, notify=False)

    def refreshed(self, rows):
        self.rows = rows
        self.populate()

    def populate(self):
        if not self.frame or not self.frame.winfo_exists():
            return
        selected = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        self.item_paths.clear()
        query = self.query.get().strip().casefold()
        sort = self.filters[[self.t(key) for key in self.filters].index(self.filter.get())]
        for path, (_, data) in sorted(self.rows.items(), key=lambda row: row[1][1][
                'created' if sort == 'pm_newest' else 'modified'], reverse=True):
            if query not in ' '.join((data['name'], data.get('player', ''), data.get('category', ''))).casefold():
                continue
            if sort == 'pm_favorite' and not data.get('favorite'):
                continue
            if sort in ('pm_completed', 'pm_active') and (data.get('completed', False) != (sort == 'pm_completed')):
                continue
            state = 'ERROR' if 'error' in data else self.t('pm_completed' if data.get('completed') else 'pm_active')
            item = hashlib.sha256(os.fsencode(path)).hexdigest()
            self.item_paths[item] = path
            self.tree.insert('', 'end', iid=item, values=(data['name'], data['modified'][:16].replace('T', ' '), state))
        self.tree.selection_set([item for item in selected if self.tree.exists(item)])

    def selected(self):
        selected = self.tree.selection()
        result = self.rows.get(self.item_paths.get(selected[0])) if selected else None
        if result and self.active and result[0].path == self.active.path:
            return self.active, result[1]
        return result

    def show_selected(self, _=None):
        selection = self.selected()
        self.image.configure(image='')
        if not selection:
            self.details.configure(text='')
            return
        project, data = selection
        self.details.configure(text='\n'.join(filter(None, (data.get('player'), data.get('category'),
                                                            data.get('description'), data.get('error')))))
        if 'error' in data:
            return

        def done(image):
            selected = self.selected()
            if image is not None and selected and selected[0].path == project.path:
                self.image_ref = ImageTk.PhotoImage(image, master=self.frame)
                self.image.configure(image=self.image_ref)
        self.submit(lambda: thumbnail(project, data), done, status=None, notify=False)

    def available(self):
        editor = getattr(self.app, '_face_editor', None)
        if self.busy or (self.app.worker and self.app.worker.is_alive()) or (
                editor is not None and editor.winfo_exists()):
            messagebox.showinfo(self.t('pm_projects'), self.t('pm_pause'), parent=self.app.root)
            return False
        return True

    def fields(self, initial):
        keys = (('name', 'pm_title'), ('description', 'pm_description'), ('player', 'col_name'),
                ('player_id', 'col_id'), ('category', 'pm_category'))
        win = tk.Toplevel(self.app.root)
        win.title(self.t('pm_edit'))
        win.transient(self.app.root)
        win.grab_set()
        frame = ttk.Frame(win, padding=10)
        frame.pack(fill='both', expand=True)
        variables = {}
        for index, (field, key) in enumerate(keys):
            ttk.Label(frame, text=self.t(key)).grid(row=index, column=0, sticky='w')
            var = variables[field] = tk.StringVar(value=initial.get(field, ''))
            ttk.Entry(frame, textvariable=var, width=42).grid(row=index, column=1, sticky='ew', pady=3)
        frame.columnconfigure(1, weight=1)
        flags = {}
        for index, field in enumerate(('favorite', 'completed'), start=len(keys)):
            flag = flags[field] = tk.BooleanVar(value=initial.get(field, False))
            ttk.Checkbutton(frame, text=self.t('pm_' + field), variable=flag).grid(row=index, column=1, sticky='w')
        result = {}

        def accept():
            values = {key: var.get().strip() for key, var in variables.items()}
            if not values['name'] or (values['player_id'] and not (
                    values['player_id'].isascii() and values['player_id'].isdigit()
                    and len(values['player_id']) <= 12)):
                messagebox.showerror(self.t('pm_projects'), self.t('pm_error'), parent=win)
                return
            result.update(values, **{key: var.get() for key, var in flags.items()})
            win.destroy()

        ttk.Button(frame, text=self.t('save'), command=accept).grid(row=8, column=1, sticky='e')
        win.bind('<Return>', lambda _: accept())
        win.bind('<Escape>', lambda _: win.destroy())
        win.wait_window()
        return result

    def create(self):
        if not self.available():
            return
        selected = self.app.tree.selection()
        row = dict(self.app.rows[selected[0]]) if selected else {}
        data = self.fields({'name': row.get('name', ''), 'player': row.get('name', ''),
                            'player_id': row.get('id', '')})
        if not data:
            return
        self.default.mkdir(parents=True, exist_ok=True)
        folder = filedialog.askdirectory(initialdir=self.default, parent=self.app.root)
        if not folder:
            return
        self.app.read_form()
        options = dict(self.app.cfg)

        def create_project():
            core = {key: data[key] for key in ('name', 'description', 'player', 'player_id', 'category')}
            project = Project.create(folder, **core)
            try:
                state = adopt(project, row if row else {'id': data['player_id']}, options)
                rebase_info(project, state)
                project.save(state, metadata=data)
                project.acquire()
            except Exception:
                project.trash()
                raise
            return project, project.read()

        def done(result):
            self.register(folder)
            self.activate(*result)
            self.refresh()
        self.flush_then(create_project, done)

    def capture(self):
        state = dict(self.state)
        row = self.app.rows.get(self.item, {})
        if row:
            state['face_id'] = row.get('id', '')
        inputs = {key: row.get(key) for key in ('photo', 'source_photo', 'sides') if key in row}
        return state, inputs, {'player': row.get('name', '')} if row else {}

    def prepare_save(self):
        project = self.active
        state, inputs, metadata = self.capture()
        days = self.app.cfg.get('project_backup_days', 30)
        version_due = self.last_version is None or time.monotonic() - self.last_version > 600

        def save():
            for key, value in inputs.items():
                if key == 'sides':
                    state[key] = [copy_photo(project, photo) for photo in value]
                else:
                    state[key] = copy_photo(project, value)
            captured = sync(project, state)
            rebase_info(project, captured)
            changed = project.save(captured, metadata=metadata)
            version = changed and version_due
            if version:
                project.checkpoint('version', 'Autosave')
            if changed:
                project.prune(days)
            return captured, version
        return save

    def saved(self, result):
        state, version = result
        if version:
            self.last_version = time.monotonic()
        # The editor may have recorded a newer draft while the write ran.
        if self.pending:
            for field in ('draft', 'exports'):
                if field in self.state:
                    state[field] = self.state[field]
        self.state = state
        self.set_status('pm_pending' if self.pending else 'pm_saved')

    def save_active(self, automatic=False):
        if self.active and not self.busy and not (self.app.worker and self.app.worker.is_alive()):
            self.pending = False
            self.submit(self.prepare_save(), self.saved, status=None if automatic else 'working',
                        notify=not automatic)
            self.next_save = time.monotonic() + self.app.cfg.get('project_autosave', 30)

    def tick(self):
        if self.active and not self.busy and time.monotonic() >= self.next_save:
            self.save_active(automatic=True)
        self.app.root.after(500, self.tick)

    def mark(self, draft=None):
        if not self.active:
            return
        if draft is not None:
            self.state['draft'] = draft
        self.pending = True
        if not self.busy:
            self.set_status('pm_pending')

    def record_export(self, row, target, kind):
        if self.active and row.get('project') == str(self.active.path):
            from .projects import now
            entries = self.state.get('exports', [])
            self.state['exports'] = [*entries[-49:], {'date': now(), 'target': str(target), 'kind': kind}]
            self.mark()

    def flush_then(self, fn, done, on_error=None):
        save = self.prepare_save() if self.active else None

        def work():
            saved = save() if save else None
            return saved, fn()

        def complete(result):
            saved, value = result
            if saved:
                self.saved(saved)
            done(value)
        self.pending = False
        self.submit(work, complete, on_error=on_error)

    def activate(self, project, data):
        if self.active and self.active is not project:
            self.active.release()
        if self.item in self.app.rows:
            self.app.tree.delete(self.item)
            self.app.rows.pop(self.item)
        self.active, self.state, self.item = project, data['state'], None
        self.pending = False
        self.next_save = time.monotonic() + self.app.cfg.get('project_autosave', 30)
        self.app.cfg['last_project'] = str(project.path)
        self.app.persist_options()
        self.last_version = None
        self.ensure_row(data)
        self.set_status('pm_saved')
        if self.item:
            self.app.project_notebook.select(self.app.project_photo_tab)

    def ensure_row(self, data=None):
        if not self.active or not self.state.get('photo'):
            return
        if data is None:
            data = self.active.read()
        root = self.active.workspace
        state = self.state
        photo = str(local_path(root, state['photo']))
        item = self.app.tree.insert('', 'end')
        self.app.rows[item] = dict(photo=photo, source_photo=str(local_path(root, state.get('source_photo') or state['photo'])),
                                   sides=[str(local_path(root, path)) for path in state.get('sides', [])],
                                   id=state.get('face_id') or data['player_id'], name=data['player'],
                                   out=str(root / 'output'), project=str(self.active.path), check=None,
                                   status=self.t('done' if state.get('built') else 'ready'))
        self.app.set_row(item)
        self.app.tree.selection_set(item)
        self.app.show_preview()
        self.item = item

    def open_project(self, project, *, recovery=False):
        if not self.available():
            return

        if self.active and self.active.path == project.path:
            project = self.active

        def load():
            acquired = project.acquire()
            try:
                project.migrate()
                data = project.materialize()
                status, issues = project.integrity(data)
                rebase_info(project, data['state'], isolate=True)
                return data, status, issues
            except Exception:
                if acquired:
                    project.release()
                raise

        def done(result):
            data, status, issues = result
            self.activate(project, data)
            if status == 'WARNING':
                self.show_integrity((status, issues))
            self.refresh()
        self.flush_then(load, done)

    def open_selected(self):
        selection = self.selected()
        if selection:
            self.open_project(selection[0])

    def recover(self):
        path = self.app.cfg.get('last_project')
        if path and Path(path, 'project.json').is_file() and not self.active and not self.busy:
            self.open_project(Project(path), recovery=True)

    def add_photo(self):
        if not self.active or not self.available():
            return
        filename = filedialog.askopenfilename(parent=self.app.root)
        if not filename:
            return
        if self.state.get('built') and not messagebox.askyesno(
                self.t('pm_projects'), self.t('pm_restore_confirm'), parent=self.app.root):
            return
        project = self.active
        state = dict(self.state)

        def work():
            state['photo'] = state['source_photo'] = copy_photo(project, filename)
            state.update(built=False, sides=[])
            state.pop('draft', None)
            output = project.workspace / 'output'
            moved = None
            if self.state.get('built') and output.is_dir():
                project.checkpoint('backup', 'before photo change')
                moved = project.workspace / ('.replaced-' + uuid.uuid4().hex)
                output.rename(moved)
            try:
                output.mkdir(exist_ok=True)
                project.save(state)
            except Exception:
                if moved is not None:
                    output.rmdir()
                    moved.rename(output)
                raise
            return project.read()
        self.flush_then(work, lambda data: self.activate(project, data))

    def edit(self):
        selection = self.selected()
        if not selection or not self.available():
            return
        project, old = selection
        data = self.fields(old)
        if not data:
            return

        def done(_):
            if self.active and self.active.path == project.path and self.item in self.app.rows:
                self.app.set_row(self.item, name=data['player'])
                if not self.state.get('built'):
                    self.app.set_row(self.item, id=data['player_id'])
            self.refresh()
        self.flush_then(lambda: project.edit(**data), done)

    def folder(self):
        selection = self.selected()
        if selection:
            os.startfile(selection[0].path)

    def duplicate(self):
        selection = self.selected()
        if not selection or not self.available():
            return
        project, data = selection
        name = simpledialog.askstring(self.t('pm_duplicate'), self.t('pm_title'),
                                      initialvalue=data['name'], parent=self.app.root)
        if name and name.strip():
            self.flush_then(lambda: project.duplicate(project.path.parent, name), lambda _: self.refresh())

    def delete(self):
        selection = self.selected()
        if not selection or not self.available():
            return
        project, data = selection
        if not messagebox.askyesno(self.t('pm_delete'), self.t('pm_confirm') + '\n\n' + data['name'],
                                   parent=self.app.root):
            return

        def done(_):
            if self.active and self.active.path == project.path:
                if self.item in self.app.rows:
                    self.app.tree.delete(self.item)
                    self.app.rows.pop(self.item)
                self.active.release()
                self.active, self.item, self.state = None, None, {}
                self.app.cfg.pop('last_project', None)
                self.app.persist_options()
            self.refresh()
        self.flush_then(project.trash, done)

    def export(self):
        selection = self.selected()
        if not selection or not self.available():
            return
        path = filedialog.asksaveasfilename(defaultextension='.ffproject', parent=self.app.root,
                                          filetypes=[('Rappelz96 FaceandMore CreationTool', '*.ffproject')])
        if path:
            self.flush_then(lambda: selection[0].export(path), lambda _: self.set_status('pm_saved'))

    def import_project(self):
        if not self.available():
            return
        file = filedialog.askopenfilename(filetypes=[('Rappelz96 FaceandMore CreationTool', '*.ffproject')], parent=self.app.root)
        if not file:
            return
        self.default.mkdir(parents=True, exist_ok=True)
        folder = filedialog.askdirectory(initialdir=self.default, parent=self.app.root)
        if folder:
            def done(_):
                self.register(folder)
                self.set_status('pm_saved')
                self.refresh()
            self.submit(lambda: Project.import_archive(folder, file), done)

    def export_team(self):
        projects = [self.rows[self.item_paths[item]][0] for item in self.tree.selection()]
        if not projects or not self.available():
            return
        name = simpledialog.askstring(self.t('team_export'), self.t('team_name'), parent=self.app.root)
        if not name or not name.strip():
            return
        path = filedialog.asksaveasfilename(defaultextension='.ffteam', parent=self.app.root,
                                          filetypes=[('Rappelz96 FaceandMore CreationTool', '*.ffteam')])
        if path:
            self.flush_then(lambda: export_team(projects, name, path), lambda _: self.set_status('pm_saved'))

    def import_team(self):
        if not self.available():
            return
        file = filedialog.askopenfilename(filetypes=[('Rappelz96 FaceandMore CreationTool', '*.ffteam')], parent=self.app.root)
        if not file:
            return

        def done(folder):
            self.register(folder)
            self.set_status('pm_saved')
            self.refresh()

        self.submit(lambda: import_team(self.default.parent / 'Teams', file), done)

    def check(self):
        selection = self.selected()
        if selection:
            self.submit(selection[0].integrity, self.show_integrity)

    def show_integrity(self, result):
        status, issues = result
        self.app.log(status + '\n' + '\n'.join(issues))
        messagebox.showinfo(self.t('pm_check'), status + '\n' + '\n'.join(issues[:20]), parent=self.app.root)

    def repair(self):
        selection = self.selected()
        if selection and self.available():
            def work():
                selection[0].repair()
                return selection[0].integrity()
            self.submit(work, self.show_integrity)

    def settings(self):
        seconds = simpledialog.askinteger(self.t('pm_settings'), self.t('pm_interval'),
                                          initialvalue=self.app.cfg.get('project_autosave', 30),
                                          minvalue=5, maxvalue=3600, parent=self.app.root)
        if seconds is None:
            return
        days = simpledialog.askinteger(self.t('pm_settings'), self.t('pm_retention'),
                                       initialvalue=self.app.cfg.get('project_backup_days', 30),
                                       minvalue=1, maxvalue=3650, parent=self.app.root)
        if days is not None:
            self.app.cfg.update(project_autosave=seconds, project_backup_days=days)
            self.app.persist_options()
            self.next_save = time.monotonic() + seconds

    def history(self):
        selection = self.selected()
        if not selection or not self.available():
            return
        project = selection[0]
        win = tk.Toplevel(self.app.root)
        win.title(self.t('pm_versions'))
        from .ui_style import fit_geometry
        fit_geometry(win, 680, 390)
        win.transient(self.app.root)
        table = ttk.Treeview(win, columns=('name', 'time', 'kind'), show='headings', selectmode='browse')
        for column, label in (('name', 'pm_title'), ('time', 'pm_recent'), ('kind', 'pm_versions')):
            table.heading(column, text=self.t(label))
        table.pack(fill='both', expand=True, padx=8, pady=8)
        bar = ttk.Frame(win)
        bar.pack(fill='x', padx=8, pady=(0, 8))
        records = {}

        def refresh():
            def done(items):
                if not win.winfo_exists():
                    return
                table.delete(*table.get_children())
                records.clear()
                for kind, record in items:
                    key = f"{kind}/{record['id']}"
                    records[key] = kind, record
                    table.insert('', 'end', iid=key, values=(record['name'], record['date'][:19].replace('T', ' '),
                                                           'ERROR' if 'error' in record else self.t('pm_' + kind)))
            self.submit(lambda: [(kind, record) for kind in ('version', 'backup')
                                 for record in project.checkpoints(kind)], done, status=None)

        def create(kind):
            name = simpledialog.askstring(self.t('pm_' + kind), self.t('pm_title'), parent=win)
            if name and name.strip():
                self.flush_then(lambda: project.checkpoint(kind, name.strip()), lambda _: refresh())

        def action(restore):
            if not table.selection() or not self.available():
                return
            kind, record = records[table.selection()[0]]
            if 'error' in record:
                self.failure(record['error'])
                return
            if restore:
                if not messagebox.askyesno(self.t('pm_restore'), self.t('pm_restore_confirm'), parent=win):
                    return

                def work():
                    data = project.restore(kind, record['id'])
                    rebase_info(project, data['state'], isolate=True)
                    return data

                def done(data):
                    if self.active and self.active.path == project.path:
                        self.activate(project, data)
                    if win.winfo_exists():
                        win.destroy()
                    self.refresh()
                self.flush_then(work, done)
            else:
                def diff():
                    current = project.read()
                    old = record['manifest']
                    added, removed, changed = compare(old, current)
                    values = [key for key in sorted(old['state'].keys() | current['state'].keys())
                              if old['state'].get(key) != current['state'].get(key)]
                    old_values = (old['state'].get('draft') or {}).get('values', {})
                    new_values = (current['state'].get('draft') or {}).get('values', {})
                    params = [f'{key}  {old_values.get(key, 0)} → {new_values.get(key, 0)}'
                              for key in sorted(old_values.keys() | new_values.keys())
                              if old_values.get(key, 0) != new_values.get(key, 0)]
                    values.extend(params)
                    return '\n'.join([*('+' + path for path in added), *('-' + path for path in removed),
                                      *('~' + path for path in changed), *('~ ' + key for key in values)])
                self.flush_then(diff, lambda text: messagebox.showinfo(self.t('pm_compare'),
                            text[:5000] or self.t('pm_same'), parent=win))
        for key, function in (('pm_version', lambda: create('version')), ('pm_backup', lambda: create('backup')),
                              ('pm_compare', lambda: action(False)), ('pm_restore', lambda: action(True))):
            ttk.Button(bar, text=self.t(key), command=function).pack(side='left', padx=3)
        refresh()

    def options_for(self, row, options):
        result = dict(options)
        if self.active and row.get('project') == str(self.active.path):
            out = self.active.workspace / 'output'
            from .project_faces import BUILD_OPTIONS
            result.update({key: value for key, value in self.state.get('options', {}).items() if key in BUILD_OPTIONS},
                          out=str(out))
            for key in ('base', 'hair'):
                value = result.get(key)
                if isinstance(value, str) and value.startswith('assets/'):
                    result[key] = str(local_path(self.active.workspace, value))
                elif isinstance(value, str) and (Path(value).is_absolute() or '/' in value or '\\' in value):
                    result[key] = options.get(key, '')
        return result
