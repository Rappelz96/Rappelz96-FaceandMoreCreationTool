"""Window for a face pack ready to share: which team, what it is called, and where the ZIP goes."""
import json
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import export_check, facepack, squad


class FacepackWindow:
    def __init__(self, app, rows, version, data_folder, on_done=lambda target, ok: None):
        self.app, self.t, self.version, self.on_done = app, app.t, version, on_done
        self.store = os.path.join(data_folder, 'facepack.json')
        teams = app.face_teams()
        self.team = {row['id']: (teams.get(row['id']) or {}).get('name') or (teams.get(row['id']) or {}).get('id', '')
                     for row in rows}
        self.rows, self.running = rows, False
        self.win = win = tk.Toplevel(app.root)
        win.title(self.t('fp_btn'))
        win.transient(app.root)
        win.resizable(False, False)
        body = ttk.Frame(win, padding=12)
        body.pack(fill='both', expand=True)
        count = dict(squad.teams([{'team': self.team[row['id']]} for row in rows]))
        self.teams = [None] + list(count)
        self.choice = ttk.Combobox(body, state='readonly', width=40, values=[
            f"{self.t('fp_all')} ({len(rows)})"] + [f"{team or self.t('sq_noteam')} ({count[team]})" for team in count])
        self.choice.current(0)
        self.choice.bind('<<ComboboxSelected>>', lambda _: self.suggest())
        remembered = self.remembered()
        self.name = tk.StringVar(value=self.t('fp_default'))
        self.author = tk.StringVar(value=remembered.get('author', ''))
        self.number = tk.StringVar(value='1.0')
        self.suggested = self.name.get()
        ttk.Label(body, text=self.t('fp_which')).grid(row=0, column=0, sticky='w', pady=3)
        self.choice.grid(row=0, column=1, sticky='w', pady=3)
        for line, (key, variable) in enumerate((('fp_name', self.name), ('fp_author', self.author),
                                                ('fp_version', self.number)), 1):
            ttk.Label(body, text=self.t(key)).grid(row=line, column=0, sticky='w', pady=3, padx=(0, 10))
            ttk.Entry(body, textvariable=variable, width=43).grid(row=line, column=1, sticky='w', pady=3)
        self.hint = ttk.Label(body, text=self.t('fp_hint'), wraplength=460, justify='left')
        self.hint.grid(row=4, column=0, columnspan=2, sticky='w', pady=(8, 6))
        self.bar = ttk.Progressbar(body, mode='determinate', length=460)
        self.bar.grid(row=5, column=0, columnspan=2, sticky='ew')
        buttons = ttk.Frame(body)
        buttons.grid(row=6, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        self.go = ttk.Button(buttons, text=self.t('fp_create'), style='Accent.TButton', command=self.create)
        self.go.pack(side='left')
        ttk.Button(buttons, text=self.t('mc_close'), command=win.destroy).pack(side='right')
        win.bind('<Escape>', lambda _: win.destroy())

    def remembered(self):
        try:
            with open(self.store, encoding='utf-8') as stream:
                data = json.load(stream)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def suggest(self):
        """The team's name as the pack's name, unless the user typed one."""
        if self.name.get().strip() not in ('', self.suggested):
            return
        team = self.teams[self.choice.current()]
        self.suggested = f"{team} Facepack" if team else self.t('fp_default')
        self.name.set(self.suggested)

    def chosen(self):
        team = self.teams[self.choice.current()]
        return [row for row in self.rows if team is None or self.team[row['id']] == team]

    def create(self):
        rows, name = self.chosen(), self.name.get().strip() or self.t('fp_default')
        if self.running or not rows:
            return
        target = filedialog.asksaveasfilename(parent=self.win, defaultextension='.zip', filetypes=[('ZIP', '*.zip')],
                                              initialfile=facepack.folder_name(name).replace(' ', '_') + '.zip')
        if not target:
            return
        author, number = self.author.get().strip(), self.number.get().strip()
        try:
            os.makedirs(os.path.dirname(self.store), exist_ok=True)
            with open(self.store, 'w', encoding='utf-8') as stream:
                json.dump({'author': author}, stream, ensure_ascii=False)
        except OSError:
            pass                                             # only a convenience
        self.running = True
        self.go.state(['disabled'])
        self.hint.configure(text=self.t('qc_running'))
        roots = [r for r in self.app.cfg.get('faces', []) if os.path.isdir(r)]

        def check():
            try:
                found, _ = export_check.check_export(rows, target, as_zip=True, roots=roots)
            except Exception as error:                       # noqa: BLE001 (shown in the window)
                self.later(lambda text=str(error): self.finished(target, error=text))
                return
            self.later(lambda: self.checked(rows, target, name, author, number, found))
        threading.Thread(target=check, daemon=True).start()

    def later(self, call):
        self.app.q.put(('call', call))

    def checked(self, rows, target, name, author, number, found):
        """Broken faces stay out of the pack, after asking; anything else stops it."""
        if not self.win.winfo_exists():
            return
        errors = [(code, params) for level, code, params in found if level == export_check.ERROR]
        broken = {params['id'] for code, params in errors if code == 'face_issue'}
        other = [self.t('ec_' + code, **params) for code, params in errors if code != 'face_issue']
        good = [row for row in rows if row['id'] not in broken]
        if other or not good:
            self.finished(target, error='\n'.join(other[:8]) or self.t('fp_nothing'))
            return
        if broken:
            names = ', '.join(f"{row['id']} {row.get('name') or ''}".strip() for row in rows if row['id'] in broken)
            if not messagebox.askyesno(self.t('fp_btn'), self.t('fp_broken', n=len(broken)) + '\n\n' + names[:600],
                                       parent=self.win):
                self.finished(None)
                return
        self.bar.configure(maximum=len(good), value=0)
        self.hint.configure(text=self.t('working'))

        def work():
            try:
                made = facepack.create(good, target, name, author, number, self.version, self.team.get,
                                       lambda done, _: self.later(lambda: self.win.winfo_exists()
                                                                  and self.bar.configure(value=done)))
            except Exception as error:                       # noqa: BLE001 (shown in the window)
                self.later(lambda text=str(error): self.finished(target, error=text))
            else:
                self.later(lambda: self.finished(target, made))
        threading.Thread(target=work, daemon=True).start()

    def finished(self, target, made=None, error=None):
        self.running = False
        if target:
            self.on_done(target, made is not None)
        if not self.win.winfo_exists():
            return
        self.go.state(['!disabled'])
        self.hint.configure(text=self.t('fp_done', faces=made['faces'], minis=made['minifaces'], path=made['zip'])
                            if made else self.t('fp_hint'))
        if error:
            messagebox.showerror(self.t('fp_btn'), error, parent=self.win)
