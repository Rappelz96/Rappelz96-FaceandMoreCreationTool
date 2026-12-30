"""Window of the quality report.  The check runs in the background; nothing is changed without a button."""
import os
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from . import quality_center
from .ui_style import column_width


class QualityCenter:
    def __init__(self, app, rows):
        self.app, self.t, self.rows = app, app.t, rows
        self.found, self.stop = [], threading.Event()
        self.undo = []                                  # (face.fpk, backup) of the repairs made in this window
        self.win = tk.Toplevel(app.root)
        self.win.title(self.t('qc_title'))
        self.win.transient(app.root)
        self.win.geometry(f'{min(1100, self.win.winfo_screenwidth() - 80)}x520')
        self.summary = ttk.Label(self.win, padding=8)
        self.summary.pack(fill='x')
        self.bar = ttk.Progressbar(self.win, mode='determinate')
        self.bar.pack(fill='x', padx=8)
        buttons = ttk.Frame(self.win, padding=8)
        buttons.pack(side='bottom', fill='x')
        ttk.Label(self.win, text=self.t('qc_scope'), padding=(8, 0), justify='left',
                  wraplength=1060).pack(side='bottom', fill='x')
        self.hint = ttk.Label(self.win, padding=(8, 4), justify='left', wraplength=1060)
        self.hint.pack(side='bottom', fill='x')
        frame = ttk.Frame(self.win, padding=(8, 8, 8, 0))
        frame.pack(fill='both', expand=True)
        columns = (('level', 'qc_col_level', 90), ('face', 'col_name', 220), ('problem', 'qc_col_problem', 700))
        self.tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show='headings')
        for column, key, width in columns:
            self.tree.heading(column, text=self.t(key))
            self.tree.column(column, width=column_width(self.tree, width), minwidth=60, stretch=column == 'problem')
        scroll = ttk.Scrollbar(frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.tree.pack(side='left', fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', lambda _: self.picked())
        self.buttons = {}
        for key, command in (('qc_show3d', self.show_3d), ('qc_repair', self.repair), ('qc_undo', self.undo_repair),
                             ('eye_editor', self.eye_editor), ('qc_select', self.select),
                             ('qc_folder', self.open_folder),
                             ('mc_create', self.minifaces), ('qc_again', self.start)):
            self.buttons[key] = ttk.Button(buttons, text=self.t(key), command=command)
            self.buttons[key].pack(side='left', padx=(0, 6))
        ttk.Button(buttons, text=self.t('mc_close'), command=self.close).pack(side='right')
        self.win.bind('<Escape>', lambda _: self.close())
        self.win.protocol('WM_DELETE_WINDOW', self.close)
        self.start()

    def close(self):
        self.stop.set()
        self.win.destroy()

    def start(self):
        app = self.app
        app.read_form()
        cfg = dict(app.cfg)
        roots = [r for r in cfg.get('faces', []) if os.path.isdir(r)]
        teams = dict(app.face_teams()) if cfg.get('team_folders') else None
        groups = {row['id']: app.team_folder(row['id'], cfg) for row in self.rows}
        export = (cfg.get('export_dir'), cfg.get('layout', 'C'), groups.get)
        self.stop = stop = threading.Event()
        self.tree.delete(*self.tree.get_children())
        self.found = []
        self.summary.configure(text=self.t('qc_running'))
        self.bar.configure(value=0, maximum=max(1, len(self.rows)))
        self.buttons['qc_again'].configure(state='disabled')
        self.picked()

        def later(call):
            app.q.put(('call', lambda: self.win.winfo_exists() and not stop.is_set() and call()))

        def work():
            try:
                found, count = quality_center.run(self.rows, roots, teams, export,
                                                  lambda i, n: later(lambda: self.bar.configure(value=i)), stop.is_set)
            except Exception as error:
                later(lambda error=str(error): self.failed(error))
            else:
                later(lambda: self.show(found, count))
        threading.Thread(target=work, daemon=True).start()

    def failed(self, error):
        self.summary.configure(text=error)
        self.buttons['qc_again'].configure(state='normal')

    def show(self, found, count):
        self.found = found
        levels = [item[1] for item in found if item[2] != 'qc_score']          # the score is no finding
        text = self.t('qc_summary', faces=count, errors=levels.count(quality_center.ERROR),
                      warnings=levels.count(quality_center.WARNING))
        text += '  ' + self.t('qc_infos', n=levels.count(quality_center.INFO))
        self.summary.configure(text=text if levels else text + '  ' + self.t('qc_ok'))
        for number, (row, level, code, params, _) in enumerate(found):
            self.tree.insert('', 'end', iid=str(number), values=(
                self.t('qc_' + level), f"{row['id']}  {row.get('name') or ''}", self.t(code, **params)))
        self.buttons['qc_again'].configure(state='normal')
        self.picked()

    def chosen(self):
        return [self.found[int(i)] for i in self.tree.selection()]

    def picked(self):
        chosen = self.chosen()
        fixes = dict.fromkeys(item[4] for item in chosen)
        self.hint.configure(text='\n'.join(self.t('qc_fix_' + fix) for fix in fixes))
        for key in ('qc_select', 'qc_folder', 'qc_show3d', 'eye_editor'):
            self.buttons[key].configure(state='normal' if chosen else 'disabled')
        self.buttons['qc_repair'].configure(
            state='normal' if any(item[4] == 'eyes' for item in chosen) else 'disabled')
        self.buttons['qc_undo'].configure(state='normal' if self.undo else 'disabled')
        self.buttons['mc_create'].configure(
            state='normal' if any(item[4] == 'mini' for item in self.found) else 'disabled')

    def select(self):
        """Mark the chosen faces in the editor list; rebuilding or assigning a team stays the user's click."""
        wanted = {(os.path.normcase(item[0]['out']), item[0]['id']) for item in self.chosen()}
        app = self.app
        items = [i for i, row in app.rows.items()
                 if (os.path.normcase(row.get('out', app.cfg['out'])), row.get('id')) in wanted]
        if not items:
            self.hint.configure(text=self.t('qc_notlisted'))
            return
        app.sidebar.show('editor')
        app.tree.selection_set(items)
        app.tree.see(items[0])

    def open_folder(self):
        row = self.chosen()[0][0]
        folder = os.path.join(row['out'], row['id'])
        if os.path.isdir(folder):
            os.startfile(folder)

    def show_3d(self):
        """The 3D view of the first chosen face, with the places of its findings ringed."""
        from .workspace import Workspace
        row = self.chosen()[0][0]
        folder = os.path.join(row['out'], row['id'])
        if not os.path.isdir(folder):
            return
        view = Workspace(self.win, self.t, folder)
        view.marks = [(item[2], self.t(item[2], **item[3])) for item in self.found
                      if item[2] != 'qc_score' and item[0]['id'] == row['id'] and item[0]['out'] == row['out']]

    def eye_editor(self):
        from .eye_editor import EyeEditor
        row = self.chosen()[0][0]
        path = os.path.join(row['out'], row['id'], '#Win', 'face.fpk')
        if os.path.isfile(path):
            EyeEditor(self.win, self.t, path, on_saved=self.start)

    def repair(self):
        rows = {(item[0]['out'], item[0]['id']): item[0] for item in self.chosen() if item[4] == 'eyes'}
        if not rows or not messagebox.askyesno(self.t('qc_title'), self.t('qc_confirm', n=len(rows)),
                                               parent=self.win):
            return
        done, errors = 0, []
        for row in rows.values():
            try:
                made = quality_center.repair_eyes(row)
            except (OSError, KeyError, ValueError) as error:
                errors.append(f"{row['id']}: {error}")
                continue
            if made:
                self.undo.append(made)
                done += 1
        messagebox.showinfo(self.t('qc_title'), '\n'.join([self.t('qc_repaired', n=done)] + errors), parent=self.win)
        self.start()

    def undo_repair(self):
        while self.undo:
            try:
                quality_center.undo(*self.undo[-1])
            except OSError as error:
                messagebox.showerror(self.t('qc_title'), str(error), parent=self.win)
                break
            self.undo.pop()
        self.start()

    def minifaces(self):
        from .face_check_ui import MinifaceCheck
        MinifaceCheck(self.app, self.rows)
