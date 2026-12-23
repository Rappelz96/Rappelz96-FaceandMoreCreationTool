"""Miniface batch dialog: choose a CSV (id;photo;zoom;dx;dy), create the minifaces, read the report."""
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import miniface_batch as mb


class MinifaceBatch:
    def __init__(self, parent, translate, out_root, background='#101a2b'):
        self.t, self.out_root = translate, out_root
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('mb_title'))
        self.win.transient(parent)
        self.win.configure(bg=background)
        self.jobs, self.events, self.stop = [], queue.Queue(), threading.Event()
        body = ttk.Frame(self.win, padding=10)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('mb_note'), wraplength=480, justify='left').pack(anchor='w')
        row = ttk.Frame(body)
        row.pack(fill='x', pady=6)
        ttk.Button(row, text=self.t('mb_choose'), command=self.choose).pack(side='left')
        ttk.Button(row, text=self.t('mb_template'), command=self.template).pack(side='left', padx=6)
        self.replace = tk.BooleanVar(value=False)
        ttk.Checkbutton(body, text=self.t('mb_replace'), variable=self.replace).pack(anchor='w')
        self.bar = ttk.Progressbar(body, maximum=1)
        self.bar.pack(fill='x', pady=6)
        self.report = tk.Text(body, width=70, height=14, wrap='word', state='disabled')
        self.report.pack(fill='both', expand=True)
        row = ttk.Frame(body)
        row.pack(fill='x', pady=(6, 0))
        self.start_button = ttk.Button(row, text=self.t('mb_start'), command=self.start, state='disabled')
        self.start_button.pack(side='left')
        self.cancel_button = ttk.Button(row, text=self.t('mb_cancel'), command=self.stop.set, state='disabled')
        self.cancel_button.pack(side='left', padx=6)
        self.win.after(100, self.poll)
        from .window_memory import remember
        remember(self.win, 'miniface_batch', size=False)

    def write(self, text):
        self.report.configure(state='normal')
        self.report.insert('end', text + '\n')
        self.report.see('end')
        self.report.configure(state='disabled')

    def reason(self, code):
        key = 'mb_r_' + code
        try:
            return self.t(key)
        except KeyError:
            return code

    def choose(self):
        path = filedialog.askopenfilename(parent=self.win, filetypes=[('CSV', '*.csv *.txt')])
        if not path:
            return
        try:
            self.jobs, problems = mb.parse_csv(path)
        except Exception as error:
            messagebox.showerror(self.t('mb_title'), str(error), parent=self.win)
            return
        self.report.configure(state='normal')
        self.report.delete('1.0', 'end')
        self.report.configure(state='disabled')
        self.write(self.t('mb_loaded', n=len(self.jobs), p=len(problems)))
        for line, code in problems:
            self.write(self.t('mb_problem', l=line, r=self.reason(code)))
        self.start_button.configure(state='normal' if self.jobs else 'disabled')

    def template(self):
        path = filedialog.asksaveasfilename(parent=self.win, defaultextension='.csv', initialfile='minifaces.csv',
                                            filetypes=[('CSV', '*.csv')])
        if path:
            with open(path, 'w', encoding='utf-8', newline='') as stream:
                stream.write(mb.TEMPLATE)

    def start(self):
        self.stop.clear()
        self.start_button.configure(state='disabled')
        self.cancel_button.configure(state='normal')
        self.bar.configure(maximum=len(self.jobs), value=0)
        jobs, replace = list(self.jobs), self.replace.get()

        def work():
            results = mb.run(jobs, self.out_root, replace, progress=lambda i, n, r: self.events.put(('step', i, r)),
                             cancelled=self.stop.is_set)
            self.events.put(('end', results))
        threading.Thread(target=work, daemon=True).start()

    def poll(self):
        try:
            while True:
                item = self.events.get_nowait()
                if item[0] == 'step':
                    self.bar.configure(value=item[1])
                    result = item[2]
                    mark = {'ok': '\u2713', 'skipped': '\u2013', 'error': '\u2717'}[result['status']]
                    self.write(f"{mark} {result['id']} {self.reason(result['detail']) if result['detail'] else ''}")
                else:
                    count = mb.summary(item[1])
                    self.write(self.t('mb_done', ok=count['ok'], sk=count['skipped'], er=count['error']))
                    self.cancel_button.configure(state='disabled')
                    self.start_button.configure(state='normal')
        except queue.Empty:
            pass
        if self.win.winfo_exists():
            self.win.after(150, self.poll)
