"""Window: compare a face photo with the 3D head of the open face (side by side or cross-fade, plus the proportions)."""
import os
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from PIL import Image, ImageTk

from . import photo_compare as pc

VIEW = 400
SIDE = 340
use_head = None      # set by the main window: callable(folder) -> text; makes a head the base head for new faces
PHOTO_TYPES = (('*.png *.jpg *.jpeg *.webp *.bmp', '*.png *.jpg *.jpeg *.webp *.bmp'),)


class PhotoCompareWindow:
    def __init__(self, parent, translate, face_dir):
        self.t, self.face_dir = translate, Path(face_dir)
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('cmp_title'))
        self.win.transient(parent)
        self.result = None
        self.shown = None
        self.busy = False
        self.done = queue.Queue()
        self.win.after(100, self.poll)
        bar = ttk.Frame(self.win, padding=8)
        bar.pack(fill='x')
        ttk.Button(bar, text=self.t('cmp_open'), command=self.choose).pack(side='left')
        ttk.Button(bar, text=self.t('cmp_before_btn'), command=self.choose_before).pack(side='left', padx=(8, 0))
        self.mode = tk.StringVar(value='over')
        ttk.Radiobutton(bar, text=self.t('cmp_over'), value='over', variable=self.mode, command=self.draw).pack(side='left', padx=(12, 0))
        ttk.Radiobutton(bar, text=self.t('cmp_side'), value='side', variable=self.mode, command=self.draw).pack(side='left', padx=(8, 0))
        self.mix = tk.DoubleVar(value=0.5)
        row = ttk.Frame(self.win, padding=(8, 0))
        row.pack(fill='x')
        self.mix_label = ttk.Label(row, text=self.t('cmp_mix'))
        self.mix_label.pack(side='left')
        ttk.Scale(row, from_=0, to=1, variable=self.mix, command=lambda _v: self.draw()).pack(side='left', fill='x', expand=True, padx=8)
        self.view = tk.Label(self.win, width=VIEW, height=VIEW, relief='sunken')
        self.view.configure(width=60, height=26)
        self.view.pack(padx=8, pady=6)
        self.report = ttk.Label(self.win, text='', justify='left', wraplength=520)
        self.report.pack(fill='x', padx=8)
        self.photo_path = None
        self.shown_dir = self.face_dir
        self.heads = []
        self.find_button = ttk.Button(self.win, text=self.t('cmp_find_btn'), command=self.find_heads, state='disabled')
        self.find_button.pack(anchor='w', padx=8, pady=(4, 0))
        self.head_box = ttk.Combobox(self.win, state='readonly', width=60)
        self.head_box.bind('<<ComboboxSelected>>', lambda _e: self.pick_head())
        self.use_button = ttk.Button(self.win, text=self.t('cmp_use_btn'), command=self.use_shown_head, state='disabled')
        ttk.Label(self.win, text=self.t('cmp_note'), foreground='#888888', wraplength=520, justify='left').pack(fill='x', padx=8, pady=6)
        from .window_memory import remember
        remember(self.win, 'photo_compare', size=False)

    def choose(self):
        path = filedialog.askopenfilename(parent=self.win, title=self.t('cmp_open'), filetypes=PHOTO_TYPES)
        if path and not self.busy:
            self.busy = True
            self.report.configure(text=self.t('cmp_wait'))
            threading.Thread(target=self.work, args=(path,), daemon=True).start()

    def choose_before(self):
        folder = filedialog.askdirectory(parent=self.win, title=self.t('cmp_before_title'))
        if folder and not self.busy:
            self.busy = True
            self.report.configure(text=self.t('cmp_wait'))
            threading.Thread(target=self.work, args=(folder, True), daemon=True).start()

    def find_heads(self):
        if self.busy or not self.photo_path:
            return
        self.busy = True
        self.report.configure(text=self.t('cmp_find_wait'))
        threading.Thread(target=self.search, args=(self.photo_path,), daemon=True).start()

    def search(self, path):
        try:
            candidates = pc.candidate_heads(path, 12, exclude=[self.face_dir], folder=self.face_dir.parent)
            rows = pc.rank_heads(path, candidates)
            result, error = dict(kind='search', rows=rows), None
        except pc.CompareError as exc:
            result, error = None, str(exc)
        except Exception as exc:  # noqa: BLE001
            result, error = None, str(exc)
        self.done.put((result, error))

    def use_shown_head(self):
        head = (self.result or {}).get('head')
        if not head or use_head is None:
            return
        try:
            name = use_head(head)
        except Exception as exc:  # noqa: BLE001 (show the problem, never crash the studio)
            self.report.configure(text=self.t('cmp_problem', e=str(exc)))
            return
        self.report.configure(text=self.t('cmp_use_done', n=name))

    def pick_head(self):
        index = self.head_box.current()
        if 0 <= index < len(self.heads) and not self.busy and self.photo_path:
            self.busy = True
            self.report.configure(text=self.t('cmp_wait'))
            threading.Thread(target=self.work, args=(self.photo_path, False, self.heads[index]), daemon=True).start()

    def work(self, path, change=False, head=None):
        try:
            if change:
                result, error = pc.compare_change(path, self.face_dir, size=VIEW), None
            else:
                result, error = pc.compare(head or self.face_dir, path, size=VIEW), None
                result['head'], result['path'] = str(head or self.face_dir), path
        except pc.CompareError as exc:
            result, error = None, str(exc)
        except Exception as exc:  # noqa: BLE001 (show any failure in the window, never crash the studio)
            result, error = None, str(exc)
        self.done.put((result, error))      # the main thread picks it up in poll(): tkinter is not thread safe

    def poll(self):
        try:
            while True:
                self.finish(*self.done.get_nowait())
        except queue.Empty:
            pass
        if self.win.winfo_exists():
            self.win.after(100, self.poll)

    def finish(self, result, error):
        self.busy = False
        if error is not None:
            key = {'photo': 'cmp_nophoto', 'render': 'cmp_norender', 'index': 'cmp_noindex'}.get(error)
            self.report.configure(text=self.t(key) if key else self.t('cmp_problem', e=error))
            return
        if result.get('kind') == 'search':
            self.heads = [row[1] for row in result['rows']]
            names = [self.t('cmp_head_row', n=os.path.basename(row[1]), f=f'{row[2]:.1f}', v=self.t('cmp_v_' + pc.verdict(row[2])))
                     for row in result['rows']]
            self.head_box.configure(values=names)
            if names:
                self.head_box.pack(anchor='w', padx=8, pady=(2, 0))
                self.use_button.pack(anchor='w', padx=8, pady=(4, 0))
                self.report.configure(text=self.t('cmp_find_done', n=len(names)))
            else:
                self.report.configure(text=self.t('cmp_find_none'))
            return
        self.result = result
        if result.get('kind') != 'change':
            self.photo_path = result.get('path')
            other = result.get('head') and os.path.normcase(result['head']) != os.path.normcase(str(self.face_dir))
            self.use_button.configure(state='normal' if other and use_head is not None else 'disabled')
            self.find_button.configure(state='normal' if self.photo_path else 'disabled')
        self.mix_label.configure(text=self.t('cmp_mix_change' if result.get('kind') == 'change' else 'cmp_mix'))
        self.report.configure(text=self.summary(result))
        self.draw()

    def summary(self, result):
        if result.get('kind') == 'change':
            share = 100.0 * result['changed']
            return self.t('cmp_nochange') if share < 0.5 else self.t('cmp_change_share', p=f'{share:.0f}')
        lines = [self.t('cmp_fit', f=f"{result['fit']:.1f}", v=self.t('cmp_v_' + pc.verdict(result['fit']))),
                 self.t('cmp_structure', f=f"{result['structure']:.1f}", v=self.t('cmp_v_' + pc.verdict(result['structure'])))]
        if result.get('head') and os.path.normcase(result['head']) != os.path.normcase(str(self.face_dir)):
            lines.append(self.t('cmp_other_head', n=os.path.basename(result['head'])))
        if abs(result['yaw']) > 12:
            lines.append(self.t('cmp_yaw', a=f"{abs(result['yaw']):.0f}"))
        lines.append(self.t('cmp_head'))
        for name, value in result['diff'].items():
            word = self.t('cmp_equal') if abs(value) < 3 else self.t('cmp_wider' if value > 0 else 'cmp_narrower')
            lines.append(f"  {self.t('cmp_m_' + name)}: {value:+.0f} %  ({word})")
        return '\n'.join(lines)

    def draw(self):
        if not self.result:
            return
        r = self.result
        if r.get('kind') == 'change':
            if self.mode.get() == 'side':
                image = Image.new('RGB', (2 * SIDE, SIDE))
                image.paste(r['before'].resize((SIDE, SIDE)), (0, 0))
                image.paste(r['after'].resize((SIDE, SIDE)), (SIDE, 0))
            else:
                image = pc.blend(r['before'], r['after'], r['mask'], self.mix.get())
        elif self.mode.get() == 'side':
            image = Image.new('RGB', (2 * SIDE, SIDE))
            image.paste(r['photo'].resize((SIDE, SIDE)), (0, 0))
            image.paste(pc.blend(r['photo'], r['warped'], r['mask'], 1.0).resize((SIDE, SIDE)), (SIDE, 0))
        else:
            image = pc.blend(r['photo'], r['warped'], r['mask'], self.mix.get())
        self.shown = ImageTk.PhotoImage(image, master=self.win)
        self.view.configure(image=self.shown, width=image.width, height=image.height)
