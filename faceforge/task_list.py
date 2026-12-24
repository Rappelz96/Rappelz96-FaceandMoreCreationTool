"""Footer list of the running tasks, one row each, shown only while two or more run at the same time.

Every value comes from the program's own bookkeeping; a task that does not count has no percentage and no
remaining time. A stop button appears only where the program could already stop that task (building faces)."""
from tkinter import ttk

from .eta import Eta

NAMES = {'manual_export': 'tl_export', 'blender_export': 'blender_export', 'blender_import': 'tl_blender_import',
         'face_audit': 'audit_title', 'face_audit_move': 'tl_audit_move', 'pre_render': 'tl_preview',
         'light_test': 'tl_preview', 'retouch_map': 'tl_preview'}


def rows(app):
    """[(key, name, done, total, eta or None, stop or None)] of everything running now."""
    out = []

    def short(text):
        return str(text).rstrip(' \u2026.')

    if getattr(app, 'run_started', None) is not None:
        counted = str(app.progress.cget('mode')) == 'determinate'
        out.append(('build', short(app.t('tl_build')), float(app.progress['value']) if counted else 0,
                    1000 if counted else 0, app._etas.get('build'), app.stop))
    photos = [key for key in app.timed_tasks if key.startswith('photo_check:')]
    for key, (task, _started) in app.timed_tasks.items():
        if key in photos:
            continue
        done, total = app.activity_percent.get(key, (0, 0))
        label = short(app.t(NAMES[key]) if key in NAMES else task)        # a project task brings its own text
        out.append((key, label, done, total, app._etas.get(key), None))
    if photos:
        out.append(('photo_check', f"{short(app.t('tl_photo_check'))} ({len(photos)})", 0, 0, None, None))
    for key, (text, done, total) in (getattr(app, 'background', None) or {}).items():
        out.append((key, short(text), done, total, None, None))
    return out


class TaskList(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app, self.lines, self.etas = app, {}, {}
        self.columnconfigure(3, weight=1)

    def show(self, items):
        """items as from rows(); the caller packs or hides the list."""
        keys = [item[0] for item in items]
        for key in list(self.lines):
            if key not in keys:
                for widget in self.lines.pop(key):
                    widget.destroy()
                self.etas.pop(key, None)
        for row, (key, label, done, total, eta, stop) in enumerate(items):
            line = self.lines.get(key)
            if line is None:
                line = self.lines[key] = (ttk.Label(self, style='Hint.TLabel'),
                                          ttk.Progressbar(self, length=180, maximum=1000),
                                          ttk.Label(self, style='Hint.TLabel'))
                if stop:
                    line = self.lines[key] = line + (ttk.Button(self, text=self.app.t('stop'), command=stop),)
            line[0].configure(text=label)
            line[1].configure(value=1000 * done / total if total else 0)
            if eta is None and total:                    # no estimate kept elsewhere: measure this row itself
                eta = self.etas.setdefault(key, Eta())
                eta.update(done, total)
            rest = eta.text(self.app.t('remaining')) if eta and total else ''
            state = f'{int(100 * done / total)} %' if total else self.app.t('working')
            line[2].configure(text=f'{state}   \u00b7   {rest}' if rest else state)
            line[0].grid(row=row, column=0, sticky='w', padx=(0, 10))
            line[1].grid(row=row, column=1, sticky='w')
            line[2].grid(row=row, column=2, sticky='w', padx=10)
            if len(line) > 3:
                line[3].grid(row=row, column=3, sticky='e', pady=1)


def refresh(app):
    """Show, update or hide the list above the footer bar."""
    if getattr(app, 'footer', None) is None or not app.progress.winfo_exists():
        return
    items = rows(app)
    view = getattr(app, 'task_list', None)
    if view is not None and not view.winfo_exists():
        view = None
    if len(items) < 2:                                   # one task: the footer bar already shows it
        if view is not None and view.winfo_manager():
            view.pack_forget()
        return
    if view is None:
        view = app.task_list = TaskList(app.footer, app)
    view.show(items)
    if not view.winfo_manager():
        view.pack(fill='x', before=app.progress, pady=(0, 4))
