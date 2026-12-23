"""Dialog: pick a saved profile and apply it to the selected faces, with progress, cancel, report and undo."""
import queue
import threading
import tkinter as tk
from tkinter import ttk

from . import batch_preset as bp


class BatchPresetDialog:
    def __init__(self, parent, translate, rows, store, background='#101a2b'):
        self.t, self.rows, self.store = translate, rows, store
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('bp_title'))
        self.win.transient(parent)
        self.win.configure(bg=background)
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.results = []
        body = ttk.Frame(self.win, padding=10)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('bp_for', n=len(rows))).pack(anchor='w')
        try:
            self.profiles = store.read()
        except ValueError:
            self.profiles = {}
        self.choice = tk.StringVar()
        self.box = ttk.Combobox(body, textvariable=self.choice, state='readonly', width=40,
                                values=sorted(self.profiles, key=str.casefold))
        self.box.pack(fill='x', pady=4)
        if self.profiles:
            self.box.current(0)
        else:
            ttk.Label(body, text=self.t('bp_none'), wraplength=380).pack(anchor='w')
        self.bar = ttk.Progressbar(body, maximum=max(1, len(rows)))
        self.bar.pack(fill='x', pady=4)
        self.report = tk.Text(body, width=64, height=14, wrap='word', state='disabled')
        self.report.pack(fill='both', expand=True)
        buttons = ttk.Frame(body)
        buttons.pack(fill='x', pady=(6, 0))
        self.start_button = ttk.Button(buttons, text=self.t('bp_start'), command=self.start,
                                       state='normal' if self.profiles else 'disabled')
        self.start_button.pack(side='left')
        self.cancel_button = ttk.Button(buttons, text=self.t('bp_cancel'), command=self.stop.set, state='disabled')
        self.cancel_button.pack(side='left', padx=6)
        self.undo_button = ttk.Button(buttons, text=self.t('bp_undo'), command=self.undo, state='disabled')
        self.undo_button.pack(side='right')
        ttk.Label(body, text=self.t('bp_note'), wraplength=420, justify='left', foreground='#888888').pack(
            anchor='w', pady=(6, 0))
        self.win.after(100, self.poll)
        from .window_memory import remember
        remember(self.win, 'batch_preset', size=False)

    def write(self, text):
        self.report.configure(state='normal')
        self.report.insert('end', text + '\n')
        self.report.see('end')
        self.report.configure(state='disabled')

    def start(self):
        name = self.choice.get()
        if not name:
            return
        values = self.profiles[name]
        self.stop.clear()
        self.results = []
        self.bar.configure(value=0)
        self.start_button.configure(state='disabled')
        self.undo_button.configure(state='disabled')
        self.cancel_button.configure(state='normal')
        self.write(self.t('bp_running', name=name))

        def work():
            results = bp.apply_profile(self.rows, values, progress=lambda i, n, r: self.events.put(('step', i, r)),
                                       cancelled=self.stop.is_set)
            self.events.put(('done', results))
        threading.Thread(target=work, daemon=True).start()

    def line(self, r):
        if r['status'] == bp.OK:
            return ('\u26a0 ' if r['issues'] else '\u2713 ') + self.t('bp_ok', id=r['id']) + \
                   ('  ' + '; '.join(r['issues'][:2]) if r['issues'] else '')
        key = {'no_info': 'bp_no_info', 'cancelled': 'bp_cancelled'}.get(r['detail'])
        return '\u2717 ' + (self.t(key, id=r['id']) if key and r['status'] == bp.SKIPPED
                            else f"{r['id']}: {r['detail']}")

    def poll(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == 'step':
                    self.bar.configure(value=event[1])
                    self.write(self.line(event[2]))
                else:
                    self.results = event[1]
                    counts = bp.summary(self.results)
                    self.write(self.t('bp_summary', ok=counts[bp.OK], warn=counts['warnings'],
                                      skipped=counts[bp.SKIPPED], error=counts[bp.ERROR]))
                    self.start_button.configure(state='normal')
                    self.cancel_button.configure(state='disabled')
                    self.undo_button.configure(state='normal' if counts[bp.OK] else 'disabled')
        except queue.Empty:
            pass
        if self.win.winfo_exists():
            self.win.after(100, self.poll)

    def undo(self):
        self.undo_button.configure(state='disabled')
        results = self.results

        def work():
            try:
                done = bp.undo(results, self.rows)
                self.events.put(('step', self.bar['value'], dict(id=', '.join(done), status=bp.OK, detail='', issues=[])))
                self.events.put(('done', []))
            except Exception as error:
                self.events.put(('step', self.bar['value'], dict(id='', status=bp.ERROR, detail=str(error), issues=[])))
        threading.Thread(target=work, daemon=True).start()
        self.write(self.t('bp_undone'))
