"""Start, 3D workspace and export pages of the Modern UI."""
import datetime
import json
import logging
import os
import shutil
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

from . import next_step
from .shell import card

LOG = logging.getLogger(__name__)
HISTORY_LIMIT = 100


def built_faces(out, rows=()):
    """Finished faces (folder with #Win/face.fpk): the list's own output folders
    and every face already in the output folder."""
    names, found = {}, {}
    for row in rows:
        pid = str(row.get('id', ''))
        if pid.isdigit():
            found[pid] = dict(row, id=pid, out=row.get('out') or out)
            names[pid] = row.get('name', '')
    try:
        for entry in os.scandir(out):
            if entry.name.isdigit() and entry.name not in found:
                found[entry.name] = {'id': entry.name, 'name': '', 'out': out, 'photo': ''}
    except OSError:
        pass
    return [row for pid, row in sorted(found.items(), key=lambda item: int(item[0]))
            if os.path.isfile(os.path.join(row['out'], pid, '#Win', 'face.fpk'))]


def read_history(path):
    try:
        with open(path, encoding='utf-8') as stream:
            data = json.load(stream)
    except (OSError, ValueError):
        return []
    return [e for e in data if isinstance(e, dict)][-HISTORY_LIMIT:] if isinstance(data, list) else []


def add_history(path, kind, target, ok=True):
    """Append one finished operation; a history problem never fails the export itself."""
    entries = read_history(path)
    entries.append({'date': datetime.datetime.now().isoformat(timespec='seconds'),
                    'kind': str(kind), 'target': str(target), 'ok': bool(ok)})
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        temporary = str(path) + '.tmp'
        with open(temporary, 'w', encoding='utf-8') as stream:
            json.dump(entries[-HISTORY_LIMIT:], stream, indent=1, ensure_ascii=False)
        os.replace(temporary, path)
    except OSError:
        LOG.exception('Cannot write export history')


def recent_faces(out, rows=(), limit=6):
    """Finished faces, newest face.fpk first: [(row, modified timestamp)]."""
    found = []
    for row in built_faces(out, rows):
        try:
            found.append((row, os.path.getmtime(os.path.join(row['out'], row['id'], '#Win', 'face.fpk'))))
        except OSError:
            continue
    return sorted(found, key=lambda item: item[1], reverse=True)[:limit]


def recent_projects(project_rows, limit=6):
    """[(path, data)] of the last changed projects; entries with a read error are left out."""
    items = [(path, data) for path, (_, data) in project_rows.items() if 'error' not in data]
    return sorted(items, key=lambda item: item[1].get('modified', ''), reverse=True)[:limit]


def diagnostics(root, out, model_path):
    """Plain facts for the dashboard: Python, landmark model present, free space of the output folder (GB or None)."""
    try:
        free = round(shutil.disk_usage(out).free / 1e9, 1)
    except OSError:
        free = None
    return {'python': sys.version.split()[0], 'model': os.path.isfile(model_path), 'free_gb': free}


class HomePage:
    def __init__(self, app, frame):
        self.app, self.t = app, app.t
        top = ttk.Frame(frame, padding=(8, 8, 8, 0))
        top.pack(fill='x')
        outer, quick = card(top, self.t('ui_quick'))
        outer.pack(side='left', fill='both', expand=True, padx=(0, 8))
        for index, (key, command, style) in enumerate((
                ('one_click', app.one_click, 'Accent.TButton'), ('add_files', app.quick_add, 'TButton'),
                ('pm_new', app.quick_new_project, 'TButton'),
                ('open_out', app.open_out, 'TButton'), ('help_open', app.open_help, 'TButton'))):
            ttk.Button(quick, text=self.t('quick_new_project' if key == 'pm_new' else key),
                       style=style, command=command).grid(          # the one-click button spans the first row
                row=(index + 1) // 2, column=(index + 1) % 2 if index else 0, columnspan=1 if index else 2,
                sticky='ew', padx=3, pady=3)
        quick.columnconfigure((0, 1), weight=1)
        outer, status = card(top, self.t('ui_status'))
        outer.pack(side='left', fill='both', expand=True)
        self.values = {}
        for column, key in enumerate(('ui_stat_photos', 'ui_stat_built', 'ui_stat_projects')):
            value = ttk.Label(status, text='0', style='Stat.TLabel')
            value.grid(row=0, column=column, padx=14, sticky='w')
            ttk.Label(status, text=self.t(key), style='CardHint.TLabel').grid(row=1, column=column, padx=14, sticky='w')
            self.values[key] = value
        self.setup = ttk.Label(status, text='', style='CardHint.TLabel', wraplength=420, justify='left')
        self.setup.grid(row=2, column=0, columnspan=3, padx=14, pady=(10, 0), sticky='w')
        self.version = ''
        self.build_path(frame)
        self.build_dashboard(frame)

    def build_path(self, frame):
        """Guided path: the steps from photo to export, what is done and what comes next."""
        outer, body = card(frame, self.t('nx_title'))
        outer.pack(fill='x', padx=8, pady=(4, 0))
        row = ttk.Frame(body, style='Panel.TFrame')
        row.pack(fill='x')
        self.path_labels = {}
        for index, (key, _page) in enumerate(next_step.STEPS):
            label = ttk.Label(row, text='', style='CardHint.TLabel')
            label.grid(row=0, column=index, padx=8, sticky='w')
            self.path_labels[key] = label
        line = ttk.Frame(body, style='Panel.TFrame')
        line.pack(fill='x', pady=(8, 0))
        self.path_hint = ttk.Label(line, text='', style='CardHint.TLabel', wraplength=640, justify='left')
        self.path_hint.pack(side='left', fill='x', expand=True)
        self.path_button = ttk.Button(line, text=self.t('nx_go'), style='Accent.TButton', command=self.go_next)
        self.path_button.pack(side='right')
        ttk.Label(body, text=self.t('nx_ways'), style='CardHint.TLabel').pack(anchor='w', pady=(6, 0))
        self.path_target = None

    def refresh_path(self):
        app = self.app
        built = len(built_faces(app.cfg['out'], app.rows.values()))
        exported = any(entry.get('ok') for entry in read_history(app.history_file))
        steps = next_step.progress(bool(app.missing_setup()), len(app.rows), built, exported)
        following = next_step.next_step(steps)
        for key, _page, done in steps:
            mark = '\u2713' if done else ('\u2192' if following and following[0] == key else '\u25cb')
            self.path_labels[key].configure(text=f"{mark} {self.t('nx_s_' + key)}",
                                            style='CardHint.TLabel' if done or not following or following[0] != key else 'CardTitle.TLabel')
        self.path_target = following[1] if following else None
        self.path_hint.configure(text=f"{self.t('nx_next')}: " + self.t('nx_h_' + (following[0] if following else 'done')))
        self.path_button.configure(state='normal' if following else 'disabled')

    def go_next(self):
        if self.path_target:
            self.app.sidebar.show(self.path_target)

    def build_dashboard(self, frame):
        """Recent faces, recent projects, export history and system facts from the data the app already has."""
        app = self.app
        row = ttk.Frame(frame, padding=(8, 8, 8, 0))
        row.pack(fill='x')
        outer, body = card(row, self.t('dash_faces'))
        outer.pack(side='left', fill='both', expand=True, padx=(0, 8))
        from .ui_style import column_width
        self.faces = ttk.Treeview(body, columns=('id', 'name', 'date'), show='headings', height=1, selectmode='browse')
        for column, key, width in (('id', 'col_id', 70), ('name', 'col_name', 150), ('date', 'ui_date', 120)):
            self.faces.heading(column, text=self.t(key).rstrip(':'))
            self.faces.column(column, width=column_width(self.faces, width), minwidth=50)
        self.faces.pack(fill='x')
        self.faces.bind('<Double-1>', self.open_face)
        outer, body = card(row, self.t('dash_projects'))
        outer.pack(side='left', fill='both', expand=True, padx=(0, 8))
        self.project_items = {}
        self.projects = ttk.Treeview(body, columns=('name', 'date'), show='headings', height=1, selectmode='browse')
        for column, key, width in (('name', 'col_name', 170), ('date', 'ui_date', 120)):
            self.projects.heading(column, text=self.t(key).rstrip(':'))
            self.projects.column(column, width=width, minwidth=50)
        self.projects.pack(fill='x')
        self.projects.bind('<Double-1>', self.open_project)
        outer, body = card(row, self.t('dash_exports'))
        outer.pack(side='left', fill='both', expand=True)
        self.exports = ttk.Treeview(body, columns=('date', 'state', 'target'), show='headings', height=1, selectmode='none')
        for column, key, width in (('date', 'ui_date', 120), ('state', 'col_status', 50), ('target', 'ui_target', 150)):
            self.exports.heading(column, text=self.t(key))
            self.exports.column(column, width=width, minwidth=40)
        self.exports.pack(fill='x')
        outer, body = card(frame, self.t('dash_diag'))
        outer.pack(fill='x', padx=8, pady=(4, 0))
        self.diag_card = outer
        self.diag = ttk.Label(body, text='', style='CardHint.TLabel', justify='left')
        self.diag.pack(anchor='w')

    def open_face(self, _event=None):
        selected = self.faces.selection()
        if not selected:
            return
        app = self.app
        app.sidebar.show('workspace')
        page = app.workspace_page
        page.refresh()
        if selected[0] in page.faces.rows:
            page.faces.tree.selection_set(selected[0])
            page.open()

    def open_project(self, _event=None):
        selected = self.projects.selection()
        path = self.project_items.get(selected[0]) if selected else None
        if not path:
            return
        tree = self.app.projects.tree
        item = next((i for i, p in self.app.projects.item_paths.items() if p == path), None)
        if item is not None and tree.exists(item):
            tree.selection_set(item)
            tree.see(item)
            tree.focus(item)

    def refresh_dashboard(self):
        app = self.app
        self.faces.delete(*self.faces.get_children())
        for row, modified in recent_faces(app.cfg['out'], app.rows.values()):
            self.faces.insert('', 'end', iid=row['id'], values=(row['id'], row.get('name', ''), stamp(modified)))
        self.projects.delete(*self.projects.get_children())
        self.project_items = {}
        for index, (path, data) in enumerate(recent_projects(app.projects.rows)):
            iid = f'p{index}'
            self.project_items[iid] = path
            self.projects.insert('', 'end', iid=iid, values=(data.get('name', ''), data.get('modified', '')[:16].replace('T', ' ')))
        self.exports.delete(*self.exports.get_children())
        for entry in reversed(read_history(app.history_file)[-6:]):
            self.exports.insert('', 'end', values=(str(entry.get('date', ''))[:16].replace('T', ' '),
                                                   '\u2713' if entry.get('ok') else '\u2717', entry.get('target', '')))
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        facts = diagnostics(here, app.cfg['out'], os.path.join(here, 'models', 'face_landmarker.task'))
        lines = [f"Rappelz96 FaceandMore CreationTool {self.version}  \u00b7  Python {facts['python']}",
                 f"{self.t('dash_model')}: " + ('\u2713' if facts['model'] else '\u2717'),
                 f"{self.t('dash_disk')}: " + (f"{facts['free_gb']} GB" if facts['free_gb'] is not None else '\u2013')]
        self.diag.configure(text=('  \u00b7  ' if app.compact else '\n').join(lines))
        for tree in (self.faces, self.projects, self.exports):
            if not tree.get_children():
                columns = list(tree['columns'])          # the note goes into the widest column, not into "ID"
                widest = max(columns, key=lambda c: tree.column(c, 'width'))
                tree.insert('', 'end', values=[self.t('dash_empty') if c == widest else '' for c in columns])

    def refresh(self):
        app = self.app
        self.values['ui_stat_photos'].configure(text=str(len(app.rows)))
        self.values['ui_stat_built'].configure(text=str(len(built_faces(app.cfg['out'], app.rows.values()))))
        self.values['ui_stat_projects'].configure(text=str(len(app.projects.rows)))
        self.refresh_dashboard()
        self.refresh_path()
        missing = app.missing_setup()
        self.setup.configure(text=self.t('ui_missing', items=', '.join(missing)) if missing else self.t('ui_ready'))


def stamp(timestamp):
    return datetime.datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M')


class FaceList:
    """Finished faces as a gallery of preview tiles or as a table (shared by the 3D and export pages)."""

    TILE = (150, 176)

    def __init__(self, parent, app, selectmode, on_open=None):
        self.app, self.on_open, self.selectmode = app, on_open, selectmode
        self.cache = {}
        self.view = tk.StringVar(value='gallery')
        self.tiles = {}
        frame = ttk.Frame(parent, style='Panel.TFrame')
        frame.pack(fill='both', expand=True)
        bar = ttk.Frame(frame, style='Panel.TFrame')
        bar.pack(fill='x', pady=(0, 6))
        for key, value in (('ui_view_gallery', 'gallery'), ('ui_view_list', 'list')):
            ttk.Radiobutton(bar, text=app.t(key), value=value, variable=self.view,
                            command=self.show_view).pack(side='left', padx=(0, 10))
        self.body = ttk.Frame(frame, style='Panel.TFrame')
        self.body.pack(fill='both', expand=True)
        self.table = ttk.Frame(self.body, style='Panel.TFrame')
        from .ui_style import column_width
        self.tree = ttk.Treeview(self.table, columns=('id', 'name', 'team', 'folder'), show='headings', height=3,
                                 selectmode=selectmode)
        for column, key, width in (('id', 'col_id', 90), ('name', 'col_name', 200), ('team', 'col_team', 140),
                                   ('folder', 'out', 360)):
            self.tree.heading(column, text=app.t(key).rstrip(':'))
            self.tree.column(column, width=column_width(self.tree, width), minwidth=60, anchor='w')
        scroll = ttk.Scrollbar(self.table, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.tree.pack(side='left', fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', lambda _: self.draw(), add='+')
        self.grid = ttk.Frame(self.body, style='Panel.TFrame')
        self.canvas = tk.Canvas(self.grid, highlightthickness=0, borderwidth=0, height=110)
        self.scroll = ttk.Scrollbar(self.grid, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.scroll.pack(side='right', fill='y')
        self.canvas.pack(side='left', fill='both', expand=True)
        self.canvas.bind('<Configure>', lambda _: self.draw())
        self.canvas.bind('<Button-1>', self.click)
        self.canvas.bind('<Control-Button-1>', lambda event: self.click(event, True))
        self.canvas.bind('<Double-1>', self.double)
        self.canvas.bind('<MouseWheel>', lambda event: self.canvas.yview_scroll(-1 * (event.delta // 120), 'units'))
        self.rows = {}
        self.show_view()

    def show_view(self):
        self.table.pack_forget()
        self.grid.pack_forget()
        (self.grid if self.view.get() == 'gallery' else self.table).pack(fill='both', expand=True)
        self.draw()

    def refresh(self):
        selected = set(self.tree.selection())
        self.rows = {row['id']: row for row in built_faces(self.app.cfg['out'], self.app.rows.values())}
        self.tree.delete(*self.tree.get_children())
        for pid, row in self.rows.items():
            team = self.app.team_label(pid) if hasattr(self.app, 'team_label') else ''
            self.tree.insert('', 'end', iid=pid, values=(pid, row.get('name', ''), team, row['out']))
        self.tree.selection_set([pid for pid in self.rows if pid in selected])
        self.draw()

    def selected(self):
        return [self.rows[pid] for pid in self.tree.selection() if pid in self.rows]

    # ---------------------------------------------------------------- gallery
    def thumbnail(self, row):
        path = os.path.join(row['out'], row['id'] + '_vorschau.png')
        try:
            stamp = os.path.getmtime(path)
        except OSError:
            return None
        cached = self.cache.get(path)
        if cached and cached[0] == stamp:
            return cached[1]
        try:
            from PIL import Image, ImageTk
            from .squad import front_view
            with Image.open(path) as image:
                image = image.convert('RGB')
                image = front_view(image)                  # the preview is a strip of views
                image.thumbnail((self.TILE[0] - 16, self.TILE[0] - 16))
                photo = ImageTk.PhotoImage(image)
        except (OSError, ValueError):
            return None
        self.cache[path] = (stamp, photo)
        return photo

    def draw(self):
        if self.view.get() != 'gallery':
            return
        style = ttk.Style(self.canvas)
        panel = style.lookup('Panel.TFrame', 'background') or '#222'
        field = style.lookup('Treeview', 'fieldbackground') or panel
        accent = style.lookup('Accent.TButton', 'background') or '#07f'
        text = style.lookup('TLabel', 'foreground') or '#fff'
        dim = style.lookup('Hint.TLabel', 'foreground') or text
        self.canvas.configure(background=panel)
        self.canvas.delete('all')
        self.tiles = {}
        width, height = self.TILE
        columns = max(1, (self.canvas.winfo_width() - 4) // (width + 10))
        selected = set(self.tree.selection())
        for index, (pid, row) in enumerate(self.rows.items()):
            x = 4 + (index % columns) * (width + 10)
            y = 4 + (index // columns) * (height + 10)
            self.tiles[pid] = (x, y, x + width, y + height)
            chosen = pid in selected
            self.canvas.create_rectangle(x, y, x + width, y + height, fill=accent if chosen else field, outline='')
            photo = self.thumbnail(row)
            if photo is not None:
                self.canvas.create_image(x + width // 2, y + 8 + (width - 16) // 2, image=photo)
            else:
                self.canvas.create_text(x + width // 2, y + width // 2, text='?', fill=dim, font=('Segoe UI', 28))
            self.canvas.create_text(x + width // 2, y + width + 2, text=pid, fill='#ffffff' if chosen else text,
                                    font=('Segoe UI Semibold', 10))
            name = (row.get('name') or '')[:22]
            if name:
                self.canvas.create_text(x + width // 2, y + width + 18, text=name, fill='#ffffff' if chosen else dim,
                                        font=('Segoe UI', 9))
        rows = (len(self.rows) + columns - 1) // columns
        self.canvas.configure(scrollregion=(0, 0, 0, 8 + rows * (height + 10)))

    def tile_at(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        for pid, (x1, y1, x2, y2) in self.tiles.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return pid
        return None

    def click(self, event, extend=False):
        pid = self.tile_at(event)
        if pid is None:
            return
        if extend and self.selectmode == 'extended':
            chosen = set(self.tree.selection()) ^ {pid}
        else:
            chosen = {pid}
        self.tree.selection_set([item for item in self.rows if item in chosen])
        self.canvas.focus_set()

    def double(self, event):
        if self.tile_at(event) is not None and self.on_open:
            self.on_open()


class WorkspacePage:
    def __init__(self, app, frame):
        self.app, self.t = app, app.t
        self.workspace = None
        self.page = frame
        self.viewer = ttk.Frame(frame)
        bar = ttk.Frame(self.viewer)
        bar.pack(fill='x', padx=8, pady=(8, 0))
        ttk.Button(bar, text='\u2190 ' + self.t('ui_view_gallery'), command=self.back).pack(side='left')
        self.title = ttk.Label(bar, style='Section.TLabel')
        self.title.pack(side='left', padx=12)
        self.stage = ttk.Frame(self.viewer)
        self.stage.pack(fill='both', expand=True, padx=8, pady=8)
        outer, body = card(frame, self.t('ui_3d'))
        self.gallery = outer
        outer.pack(fill='both', expand=True, padx=8, pady=8)
        self.empty = ttk.Label(body, text='', style='CardHint.TLabel')
        self.empty.pack(anchor='w')
        self.faces = FaceList(body, app, 'browse', on_open=self.open)
        self.faces.tree.bind('<Double-1>', lambda _: self.open())
        bar = ttk.Frame(body, style='Panel.TFrame')
        bar.pack(fill='x', pady=(8, 0))
        ttk.Button(bar, text=self.t('ui_open_3d'), style='Accent.TButton', command=self.open).pack(side='left')
        ttk.Button(bar, text=self.t('bb_edit'), command=app.edit_in_blender).pack(side='left', padx=(6, 0))
        ttk.Button(bar, text=self.t('blender_export'), command=app.export_blender).pack(side='left', padx=6)
        ttk.Button(bar, text='Blender \u2192 PES', command=app.import_blender).pack(side='left')
        ttk.Button(bar, text='Blender \u25b6', command=app.open_blender).pack(side='left', padx=6)

    def refresh(self):
        self.faces.refresh()
        self.empty.configure(text='' if self.faces.rows else self.t('ui_no_faces'))

    def open(self):
        selected = self.faces.selected()
        if not selected:
            messagebox.showinfo(self.t('ui_3d'), self.t('ui_pick_face'), parent=self.app.root)
            return
        worker, editor = self.app.worker, getattr(self.app, '_face_editor', None)
        # A running build or an open slider editor writes the same files.
        if (worker and worker.is_alive()) or (editor is not None and editor.winfo_exists()):
            messagebox.showinfo(self.t('ui_3d'), self.t('busy'), parent=self.app.root)
            return
        folder = os.path.join(selected[0]['out'], selected[0]['id'])
        if self.workspace is None or self.workspace.closed:
            from .workspace import Workspace
            self.workspace = Workspace(self.stage, self.t, folder, embed=True)
        else:
            self.workspace.set_folder(folder)
        self.title.configure(text=f"{selected[0]['id']}  {selected[0].get('name', '')}".strip())
        self.gallery.pack_forget()
        self.viewer.pack(fill='both', expand=True)

    def back(self):
        if self.workspace is not None and not self.workspace.closed and not self.workspace.may_discard():
            return
        self.viewer.pack_forget()
        self.gallery.pack(fill='both', expand=True, padx=8, pady=8)


class ExportPage:
    def __init__(self, app, frame):
        self.app, self.t = app, app.t
        outer, body = card(frame, self.t('ui_export'))
        outer.pack(fill='both', expand=True, padx=8, pady=8)
        self.empty = ttk.Label(body, text='', style='CardHint.TLabel')
        self.empty.pack(anchor='w')
        self.faces = FaceList(body, app, 'extended')
        bar = ttk.Frame(body, style='Panel.TFrame')
        bar.pack(fill='x', pady=(8, 0))
        for key, command, style in (
                ('export_selected', app.export_selected, 'Accent.TButton'),
                ('export_zip', lambda: app.export_selected(as_zip=True), 'TButton'),
                ('fp_btn', self.make_pack, 'TButton'),
                ('gc_btn', app.open_game_center, 'TButton'), ('mb_btn', app.open_miniface_batch, 'TButton'),
                ('open_out', app.open_out, 'TButton'), ):
            ttk.Button(bar, text=self.t(key), style=style, command=command).pack(side='left', padx=(0, 6))
        checks = ttk.Frame(body, style='Panel.TFrame')           # a second row: one would not fit the window
        checks.pack(fill='x', pady=(6, 0))
        for key, command in (('sg_btn', self.find_gaps), ('sq_btn', self.show_squad), ('qc_title', self.check_quality), ('mc_title', self.check_minifaces),
                             ('cp_btn', self.compare_faces)):
            ttk.Button(checks, text=self.t(key), command=command).pack(side='left', padx=(0, 6))
        self.progress = ttk.Progressbar(body, mode='determinate', style='Glow.Horizontal.TProgressbar')
        self.progress.pack(fill='x', pady=(8, 0))
        self.running = False
        self.options = ttk.Frame(frame)
        self.options.pack(fill='x')
        outer, body = card(frame, self.t('ui_history'))
        outer.pack(fill='x', padx=8, pady=8)
        self.history = ttk.Treeview(body, columns=('date', 'kind', 'state', 'target'), show='headings', height=3,
                                    selectmode='browse')
        for column, key, width in (('date', 'ui_date', 140), ('kind', 'ui_kind', 180),
                                   ('state', 'col_status', 90), ('target', 'ui_target', 440)):
            self.history.heading(column, text=self.t(key))
            self.history.column(column, width=width, minwidth=60)
        self.history.pack(fill='x')

    def refresh(self):
        self.faces.refresh()
        self.empty.configure(text='' if self.faces.rows else self.t('ui_no_faces'))
        self.refresh_history()

    def check_minifaces(self):
        from .face_check_ui import MinifaceCheck
        chosen = self.faces.selected() or list(self.faces.rows.values())
        MinifaceCheck(self.app, chosen)

    def make_pack(self):
        self.app.open_facepack(self.faces.selected() or list(self.faces.rows.values()))

    def find_gaps(self):
        from .squad_list_ui import GapFinder
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        GapFinder(self.app, os.path.join(here, 'Data'))

    def show_squad(self):
        from .squad_ui import SquadOverview
        SquadOverview(self.app, self.faces.selected() or list(self.faces.rows.values()))

    def check_quality(self):
        from .quality_center_ui import QualityCenter
        chosen = self.faces.selected() or list(self.faces.rows.values())
        QualityCenter(self.app, chosen)

    def compare_faces(self):
        from .face_check_ui import compare
        compare(self.app, self.faces.selected())

    def refresh_history(self):
        self.history.delete(*self.history.get_children())
        for entry in reversed(read_history(self.app.history_file)):
            key = str(entry.get('kind', ''))
            kind = self.t(key) if key in ('export_selected', 'export_zip', 'blender_export', 'install') else (
                self.t({'gc_install': 'gc_hist_install', 'gc_undo': 'gc_hist_undo'}[key]) if key in ('gc_install', 'gc_undo') else key)
            self.history.insert('', 'end', values=(str(entry.get('date', '')).replace('T', ' '), kind,
                                                   '\u2713' if entry.get('ok') else '\u2717',
                                                   entry.get('target', '')))

    def set_running(self, running):
        if running == self.running:
            return
        self.running = running
        if running:
            self.progress.configure(mode='indeterminate')
            self.progress.start(12)
        else:
            self.progress.stop()
            self.progress.configure(mode='determinate', value=0)
