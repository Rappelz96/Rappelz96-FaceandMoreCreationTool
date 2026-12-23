"""Game Integration Center dialog: find mod folders, install the selected faces, undo earlier installs."""
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import game_center as gc
from .setupcheck import inspect_face_folder


class GameCenter:
    def __init__(self, parent, translate, rows, remembered='', remember=None, record=None, background='#101a2b',
                 sider=''):
        self.t, self.remember, self.record = translate, remember, record
        self.rows = [row for row in rows if gc.is_built(row)]
        self.skipped = len(rows) - len(self.rows)
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('gc_title'))
        self.win.transient(parent)
        self.win.configure(bg=background)
        self.events = queue.Queue()
        self.mods = {}
        body = ttk.Frame(self.win, padding=10)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('gc_intro'), wraplength=520, justify='left').pack(anchor='w')
        row = ttk.Frame(body)
        row.pack(fill='x', pady=6)
        self.choice = tk.StringVar(value=remembered or gc.default_mod(sider))
        self.box = ttk.Combobox(row, textvariable=self.choice, width=60)
        self.box.pack(side='left', fill='x', expand=True)
        ttk.Button(row, text=self.t('gc_find'), command=self.find).pack(side='left', padx=4)
        ttk.Button(row, text=self.t('gc_browse'), command=self.browse).pack(side='left')
        self.info = ttk.Label(body, text='', wraplength=520, justify='left')
        self.info.pack(anchor='w')
        self.report = tk.Text(body, width=70, height=12, wrap='word', state='disabled')
        self.report.pack(fill='both', expand=True, pady=6)
        self.bar = ttk.Progressbar(body, mode='determinate', maximum=1)
        self.bar.pack(fill='x', pady=(0, 6))
        buttons = ttk.Frame(body)
        buttons.pack(fill='x')
        self.install_button = ttk.Button(buttons, text=self.t('gc_install', n=len(self.rows)), command=self.install)
        self.install_button.pack(side='left')
        if not self.rows:
            self.install_button.state(['disabled'])
        ttk.Button(buttons, text=self.t('gc_undo'), command=self.undo_last).pack(side='right')
        self.win.after(100, self.poll)
        self.show_plan()
        from .window_memory import remember
        remember(self.win, 'game_center')

    def write(self, text):
        self.report.configure(state='normal')
        self.report.insert('end', text + '\n')
        self.report.see('end')
        self.report.configure(state='disabled')

    def mod_root(self):
        return gc.resolve_mod(self.choice.get())

    def browse(self):
        folder = filedialog.askdirectory(title=self.t('gc_browse'), parent=self.win)
        if folder:
            self.choice.set(folder)
            self.show_plan()

    def find(self):
        self.info.configure(text=self.t('gc_searching'))

        def work():
            found = [m for livecpk in gc.find_livecpk(gc.default_roots()) for m in gc.mod_folders(livecpk)]
            self.events.put(('found', found))
        threading.Thread(target=work, daemon=True).start()

    def show_plan(self):
        root = self.mod_root()
        self.report.configure(state='normal')
        self.report.delete('1.0', 'end')
        self.report.configure(state='disabled')
        if not root:
            self.write(self.t('gc_none'))
            return
        for item in gc.plan(self.rows, root):
            self.write(('\u21bb ' if item['replaces'] else '+ ') + f"{item['id']}  \u2192  {item['face_dst']}")
        for _path, data in gc.installs(root)[:5]:
            self.write(f"\u00b7 {data['date']}: {len(data['entries'])}" + (' (\u21b6)' if data.get('undone') else ''))

    def install(self):
        root = self.mod_root()
        if not root:
            messagebox.showinfo(self.t('gc_title'), self.t('gc_none'), parent=self.win)
            return
        problems = []
        for row in self.rows:
            result = inspect_face_folder(str(Path(row['out']) / str(row['id'])))
            if result['issues']:
                problems.append(f"{row['id']}: {result['issues'][0]}")
        if problems:
            messagebox.showerror(self.t('gc_title'), self.t('gc_broken') + '\n' + '\n'.join(problems[:8]), parent=self.win)
            return
        replaced = sum(1 for item in gc.plan(self.rows, root) if item['replaces'])
        if not messagebox.askyesno(self.t('gc_title'), self.t('gc_confirm', n=len(self.rows), r=replaced, p=str(root)),
                                   parent=self.win):
            return
        self.install_button.configure(state='disabled')
        self.bar.configure(value=0, maximum=max(1, len(self.rows)))
        self.installed = (root, len(self.rows), replaced)

        def work():
            try:
                self.events.put(('done', gc.install(self.rows, root, lambda i, n: self.events.put(('step', (i, n))))))
            except Exception as error:
                self.events.put(('error', str(error)))
        threading.Thread(target=work, daemon=True).start()

    def finish(self, root, installed, replaced):
        """Summary, and the sider.ini line if Sider does not load this mod folder yet."""
        self.write(self.t('install_done', ok=installed, bak=replaced, skip=self.skipped, p=str(root)))
        sider = gc.sider_of(root)
        try:
            if sider and gc.missing_root(sider, root) and messagebox.askyesno(
                    self.t('gc_title'), self.t('install_ini', line=gc.root_line(root)), parent=self.win):
                gc.add_root(sider, root)
        except OSError as error:
            messagebox.showerror(self.t('gc_title'), self.t('gc_failed') + '\n' + str(error), parent=self.win)

    def undo_last(self):
        root = self.mod_root()
        todo = [(p, d) for p, d in gc.installs(root) if not d.get('undone')] if root else []
        if not todo:
            messagebox.showinfo(self.t('gc_title'), self.t('gc_nothing_undo'), parent=self.win)
            return
        if messagebox.askyesno(self.t('gc_title'), self.t('gc_undo_confirm', d=todo[0][1]['date']), parent=self.win):
            gc.undo(todo[0][0])
            if self.record:
                self.record('gc_undo', str(root), True)
            self.show_plan()
            self.write(self.t('gc_undone'))

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == 'step':
                    self.bar.configure(value=value[0], maximum=max(1, value[1]))
                elif kind == 'found':
                    names = [str(p) for p in value]
                    self.box.configure(values=names)
                    self.info.configure(text=self.t('gc_found', n=len(names)))
                    if names and not self.choice.get():
                        self.choice.set(names[0])
                    self.show_plan()
                elif kind == 'done':
                    self.install_button.configure(state='normal')
                    if self.remember:
                        self.remember(self.choice.get())
                    if self.record:
                        self.record('gc_install', self.choice.get(), True)
                    self.show_plan()
                    self.write(self.t('gc_done'))
                    self.finish(*self.installed)
                else:
                    self.install_button.configure(state='normal')
                    if self.record:
                        self.record('gc_install', self.choice.get(), False)
                    messagebox.showerror(self.t('gc_title'), self.t('gc_failed') + '\n' + value, parent=self.win)
        except queue.Empty:
            pass
        if self.win.winfo_exists():
            self.win.after(150, self.poll)
