"""Application-side controls for selecting, validating and handing off an update."""
import os
from pathlib import Path
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .update_installer import InstallerError, STATE, check_backup, inside, latest_history, prepare
from .updates import download_folder, download_selective


def text_colours(widget):
    style = ttk.Style(widget)
    return dict(background=style.lookup('TLabel', 'background') or widget.winfo_toplevel().cget('background'),
                foreground=style.lookup('TLabel', 'foreground') or 'black')


class UpdateUI:
    def __init__(self, app, directory, version):
        self.app, self.root, self.directory = app, app.root, Path(directory)
        self.version = version
        self.release = None
        self.active = False
        self.handing_off = False

    @property
    def t(self):
        return self.app.ut

    def build(self, frame, flow):
        bar = ttk.Frame(frame)
        bar.grid(row=4, column=0, columnspan=3, sticky='ew', pady=(8, 0))
        for key, command in (('download', self.download), ('install_zip', self.choose), ('history', self.history),
                             ('restore', self.choose_backup)):
            ttk.Button(bar, text=self.t(key), command=command).pack(side='left', padx=(0, 5))
        flow(bar)

    def can_exit(self):
        projects = getattr(self.app, 'projects', None)
        editor = getattr(self.app, '_face_editor', None)
        if ((self.app.worker and self.app.worker.is_alive()) or self.app.timed_tasks
                or (projects and projects.busy) or (editor is not None and editor.winfo_exists())):
            messagebox.showinfo(self.t('updates'), self.t('pause'), parent=self.root)
            return False
        return True

    def choose(self):
        if self.active or not self.can_exit():
            return
        path = filedialog.askopenfilename(parent=self.root, title=self.t('install_zip'), initialdir=self.downloads(),
                                         filetypes=[('ZIP', '*.zip')])
        if path:
            archive = Path(path)
            self.validate(archive)

    def downloads(self):
        return download_folder(self.app.cfg.get('update_download_folder'))

    def download(self):
        if self.active:
            return
        if not self.release:
            self.app.check_updates(manual=True)
            return
        if not self.release.get('asset'):
            import webbrowser
            webbrowser.open(self.release['url'])
            return
        if not self.can_exit():
            return
        release = self.release
        self.app.read_form()
        repository = self.app.cfg['update_repository']
        destination = self.downloads()

        def work(cancelled):
            archive = download_selective(release, destination, repository, self.directory, cancelled)
            data = prepare(self.directory, archive, release['version'], cancelled)
            return archive, data

        self.task('downloading', work, lambda result: self.confirm(*result, expected=release['version']))

    def validate(self, archive):
        self.task('checking_zip', lambda cancelled: prepare(self.directory, archive, cancelled=cancelled),
                  lambda data: self.confirm(archive, data))

    def task(self, label, work, done):
        if self.active:
            return
        self.active = True
        cancel = threading.Event()
        dialog = tk.Toplevel(self.root)
        dialog.title(self.t('updates'))
        dialog.transient(self.root)
        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text=self.t(label), width=48).pack(anchor='w')
        progress = ttk.Progressbar(frame, mode='indeterminate', length=300)
        progress.pack(fill='x', pady=8)
        progress.start(12)
        ttk.Button(frame, text=self.t('cancel'), command=cancel.set).pack(anchor='e')
        dialog.protocol('WM_DELETE_WINDOW', cancel.set)
        dialog.grab_set()

        def receive(result=None, error=None):
            self.active = False
            progress.stop()
            dialog.destroy()
            if cancel.is_set():
                return
            if error:
                self.failure(error)
            else:
                try:
                    done(result)
                except (OSError, ValueError, tk.TclError) as problem:
                    self.failure(problem)

        def worker():
            try:
                result = work(cancel.is_set)
            except Exception as error:
                self.app.q.put(('call', lambda issue=error: receive(error=issue)))
            else:
                self.app.q.put(('call', lambda: receive(result)))
        threading.Thread(target=worker, daemon=True).start()

    def failure(self, error):
        from .update_installer import safe_log
        safe_log(self.directory, 'rejected', error=str(error))
        code = error.code if isinstance(error, InstallerError) else 'invalid'
        self.app.log(f'{self.t(code)} {error}')
        messagebox.showerror(self.t('updates'), self.t(code) + '\n\n' + str(error), parent=self.root)

    def confirm(self, archive, data, expected=None):
        win = tk.Toplevel(self.root)
        win.title(self.t('install_zip'))
        win.transient(self.root)
        frame = ttk.Frame(win, padding=14)
        frame.pack(fill='both', expand=True)
        size = archive.stat().st_size / 1024**2
        ttk.Label(frame, text=self.t('summary', current=self.version, version=data['version'],
                                      size=f'{size:.2f}'), justify='left').pack(anchor='w')
        comparison = data.get('comparison', {})
        if comparison:
            text = tk.Text(frame, height=9, width=62, wrap='word', **text_colours(win))
            for key in ('changed', 'added', 'unchanged', 'protected'):
                names = comparison.get(key, [])
                label = self.t('cmp_' + key).upper()
                text.insert('end', f'{label} ({len(names)})\n' + '\n'.join(names) + '\n\n')
            text.configure(state='disabled')
            text.pack(fill='both', expand=True, pady=8)
        notes = data.get('notes') or ((self.release or {}).get('notes', '') if expected else '')
        if notes:
            text = tk.Text(frame, height=9, width=62, wrap='word', **text_colours(win))
            text.insert('end', notes)
            text.configure(state='disabled')
            text.pack(fill='both', expand=True, pady=8)
        buttons = ttk.Frame(frame)
        buttons.pack(fill='x', pady=(6, 0))

        def accept():
            win.destroy()
            self.handoff([str(archive), *(['--expected', expected] if expected else [])])

        ttk.Button(buttons, text=self.t('cancel'), command=win.destroy).pack(side='right')
        ttk.Button(buttons, text=self.t('install_zip'), style='Accent.TButton', command=accept).pack(side='right', padx=4)
        win.bind('<Escape>', lambda _: win.destroy())
        win.grab_set()

    def handoff(self, options):
        if self.handing_off or not self.can_exit():
            return
        self.handing_off = True

        def launch(_=None):
            try:
                self.app.persist_options()
                command = [sys.executable, '-I', '-X', 'utf8', str(self.directory / 'tools/install_update.py'),
                           '--gui', '--restart', '--wait-pid', str(os.getpid()), '--lang', self.app.cfg['lang'],
                           '--theme', self.app.cfg.get('theme', 'original'), *options]
                subprocess.Popen(command, cwd=self.directory, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            except (OSError, ValueError) as error:
                self.handing_off = False
                self.failure(error)
            else:
                self.root.destroy()

        projects = self.app.projects
        if projects.active:
            projects.flush_then(lambda: None, launch, on_error=lambda: setattr(self, 'handing_off', False))
        else:
            launch()

    def history(self):
        def show(entries):
            lines = [f"{entry.get('date', '')}  {self.t('event_' + entry.get('event', 'failed'))}  "
                     f"{entry.get('version', '')}  {entry.get('error', '')}" for entry in reversed(entries)]
            win = tk.Toplevel(self.root)
            win.title(self.t('history'))
            win.transient(self.root)
            view = tk.Text(win, wrap='word', width=82, height=15, **text_colours(win))
            view.pack(fill='both', expand=True, padx=8, pady=8)
            view.insert('end', '\n'.join(lines) or '—')
            view.configure(state='disabled')
        self.task('checking_zip', lambda _: latest_history(self.directory), show)

    def choose_backup(self):
        if self.active or not self.can_exit():
            return
        base = inside(self.directory, f'{STATE}/backups')
        if not base.is_dir():
            messagebox.showinfo(self.t('updates'), self.t('no_backup'), parent=self.root)
            return
        chosen = filedialog.askdirectory(parent=self.root, title=self.t('restore'), initialdir=base, mustexist=True)
        if not chosen:
            return
        path = Path(chosen).resolve()
        if path.parent != base:
            self.failure(InstallerError('backup_failed'))
            return

        def confirm(result):
            _, data = result
            if messagebox.askyesno(self.t('restore'), self.t('restore_confirm', version=data['version']),
                                   parent=self.root):
                self.handoff(['--restore', path.name])
        self.task('checking_zip', lambda cancelled: check_backup(self.directory, path.name, cancelled), confirm)
