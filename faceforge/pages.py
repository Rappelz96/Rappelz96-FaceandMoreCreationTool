"""Start, 3D workspace and export pages of the Modern UI."""
import datetime
import json
import logging
import os
from pathlib import Path
from tkinter import ttk, messagebox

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


class HomePage:
    def __init__(self, app, frame):
        self.app, self.t = app, app.t
        top = ttk.Frame(frame, padding=(8, 8, 8, 0))
        top.pack(fill='x')
        outer, quick = card(top, self.t('ui_quick'))
        outer.pack(side='left', fill='both', expand=True, padx=(0, 8))
        for index, (key, command, style) in enumerate((
                ('add_files', app.quick_add, 'Accent.TButton'), ('pm_new', app.quick_new_project, 'TButton'),
                ('open_out', app.open_out, 'TButton'), ('help_open', app.open_help, 'TButton'))):
            ttk.Button(quick, text='+ ' + self.t('ui_stat_projects') if key == 'pm_new' else self.t(key),
                       style=style, command=command).grid(
                row=index // 2, column=index % 2, sticky='ew', padx=3, pady=3)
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

    def refresh(self):
        app = self.app
        self.values['ui_stat_photos'].configure(text=str(len(app.rows)))
        self.values['ui_stat_built'].configure(text=str(len(built_faces(app.cfg['out'], app.rows.values()))))
        self.values['ui_stat_projects'].configure(text=str(len(app.projects.rows)))
        missing = app.missing_setup()
        self.setup.configure(text=self.t('ui_missing', items=', '.join(missing)) if missing else self.t('ui_ready'))


class FaceList:
    """Table of finished faces shared by the 3D and export pages."""

    def __init__(self, parent, app, selectmode):
        self.app = app
        frame = ttk.Frame(parent, style='Panel.TFrame')
        frame.pack(fill='both', expand=True)
        self.tree = ttk.Treeview(frame, columns=('id', 'name', 'folder'), show='headings', height=9,
                                 selectmode=selectmode)
        for column, key, width in (('id', 'col_id', 90), ('name', 'col_name', 200), ('folder', 'out', 360)):
            self.tree.heading(column, text=app.t(key).rstrip(':'))
            self.tree.column(column, width=width, minwidth=60, anchor='w')
        scroll = ttk.Scrollbar(frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.tree.pack(side='left', fill='both', expand=True)
        self.rows = {}

    def refresh(self):
        selected = set(self.tree.selection())
        self.rows = {row['id']: row for row in built_faces(self.app.cfg['out'], self.app.rows.values())}
        self.tree.delete(*self.tree.get_children())
        for pid, row in self.rows.items():
            self.tree.insert('', 'end', iid=pid, values=(pid, row.get('name', ''), row['out']))
        self.tree.selection_set([pid for pid in self.rows if pid in selected])

    def selected(self):
        return [self.rows[pid] for pid in self.tree.selection() if pid in self.rows]


class WorkspacePage:
    def __init__(self, app, frame):
        self.app, self.t = app, app.t
        self.workspace = None
        outer, body = card(frame, self.t('ui_3d'))
        outer.pack(fill='both', expand=True, padx=8, pady=8)
        self.empty = ttk.Label(body, text='', style='CardHint.TLabel')
        self.empty.pack(anchor='w')
        self.faces = FaceList(body, app, 'browse')
        self.faces.tree.bind('<Double-1>', lambda _: self.open())
        bar = ttk.Frame(body, style='Panel.TFrame')
        bar.pack(fill='x', pady=(8, 0))
        ttk.Button(bar, text=self.t('ui_open_3d'), style='Accent.TButton', command=self.open).pack(side='left')
        ttk.Button(bar, text=self.t('blender_export'), command=app.export_blender).pack(side='left', padx=6)
        ttk.Button(bar, text='Blender \u2192 PES', command=app.import_blender).pack(side='left')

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
            self.workspace = Workspace(self.app.root, self.t, folder)
        else:
            self.workspace.set_folder(folder)
            self.workspace.win.lift()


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
                ('install', app.install_sider, 'TButton'), ('open_out', app.open_out, 'TButton')):
            ttk.Button(bar, text=self.t(key), style=style, command=command).pack(side='left', padx=(0, 6))
        self.progress = ttk.Progressbar(body, mode='determinate', style='Glow.Horizontal.TProgressbar')
        self.progress.pack(fill='x', pady=(8, 0))
        self.running = False
        self.options = ttk.Frame(frame)
        self.options.pack(fill='x')
        outer, body = card(frame, self.t('ui_history'))
        outer.pack(fill='x', padx=8, pady=8)
        self.history = ttk.Treeview(body, columns=('date', 'kind', 'state', 'target'), show='headings', height=5,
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

    def refresh_history(self):
        self.history.delete(*self.history.get_children())
        for entry in reversed(read_history(self.app.history_file)):
            key = str(entry.get('kind', ''))
            kind = self.t(key) if key in ('export_selected', 'export_zip', 'blender_export', 'install') else key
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
