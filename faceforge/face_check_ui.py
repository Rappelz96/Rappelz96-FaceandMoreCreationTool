"""Windows of the export page: check the minifaces, and look at several finished faces side by side."""
import os
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from PIL import Image, ImageOps, ImageTk

from . import miniface_batch, miniface_check

COMPARE_MOST = 4


def label(row):
    return f"{row['id']}  {row.get('name') or ''}".strip()


class MinifaceCheck:
    def __init__(self, app, faces):
        self.app, self.t, self.faces = app, app.t, faces
        self.win = tk.Toplevel(app.root)
        self.win.title(self.t('mc_title'))
        self.win.transient(app.root)
        self.text = tk.Text(self.win, width=70, height=18, wrap='word', padx=10, pady=8, borderwidth=0)
        self.text.pack(fill='both', expand=True)
        bar = ttk.Frame(self.win, padding=8)
        bar.pack(fill='x')
        self.create = ttk.Button(bar, text=self.t('mc_create'), style='Accent.TButton', command=self.start)
        self.create.pack(side='left')
        ttk.Button(bar, text=self.t('mc_close'), command=self.win.destroy).pack(side='right')
        self.win.bind('<Escape>', lambda _: self.win.destroy())
        self.failed = []
        self.show()

    def show(self):
        missing, same = miniface_check.check(self.faces)
        self.missing = [row for row in missing if row.get('photo') and os.path.isfile(row['photo'])]
        lines = [self.t('mc_count', n=len(self.faces), missing=len(missing), same=len(same))]
        if missing:
            lines += ['', self.t('mc_missing') + ':'] + ['  ' + label(row) for row in missing]
        if same:
            lines += ['', self.t('mc_same') + ':'] + ['  ' + '  |  '.join(map(label, group)) for group in same]
        if self.failed:
            lines += ['', self.t('mc_failed') + ':'] + ['  ' + text for text in self.failed]
        self.text.configure(state='normal')
        self.text.delete('1.0', 'end')
        self.text.insert('1.0', '\n'.join(lines))
        self.text.configure(state='disabled')
        self.create.configure(state='normal' if self.missing else 'disabled')

    def start(self):
        self.create.configure(state='disabled')
        rows = list(self.missing)

        def work():
            failed = []
            for row in rows:                  # each face has its own output folder (team folders)
                job = {'id': row['id'], 'photo': row['photo'], 'zoom': 1.0, 'dx': 0.0, 'dy': 0.0}
                result = miniface_batch.run([job], row['out'])[0]
                if result['status'] == miniface_batch.ERROR:
                    failed.append(f"{label(row)}: {result['detail']}")
            self.app.root.after(0, lambda: self.done(failed))
        threading.Thread(target=work, daemon=True).start()

    def done(self, failed):
        if self.win.winfo_exists():
            self.failed = failed
            self.show()


def preview(row, size):
    """Front view of a finished face (first picture of the preview strip), None without one."""
    try:
        with Image.open(os.path.join(row['out'], row['id'] + '_vorschau.png')) as image:
            image = image.convert('RGB')
            if image.width > image.height * 2:
                image = image.crop((0, 0, image.width // 4, image.height))
            return ImageOps.contain(image, size)
    except (OSError, ValueError):
        return None


def photo(row, size):
    try:
        with Image.open(row.get('photo') or '') as image:
            image = ImageOps.exif_transpose(image).convert('RGBA')
            back = Image.new('RGBA', image.size, (38, 40, 45, 255))
            return ImageOps.contain(Image.alpha_composite(back, image).convert('RGB'), size)
    except (OSError, ValueError):
        return None


def compare(app, rows):
    """Window with 2 to 4 faces side by side: the built head above, its photo below."""
    if not 2 <= len(rows) <= COMPARE_MOST:
        messagebox.showinfo(app.t('cp_btn'), app.t('cp_pick'), parent=app.root)
        return None
    win = tk.Toplevel(app.root)
    win.title(app.t('cp_btn'))
    win.transient(app.root)
    size = (min(360, (win.winfo_screenwidth() - 120) // len(rows)), (win.winfo_screenheight() - 200) // 2)
    win.pictures = []
    for column, row in enumerate(rows):
        ttk.Label(win, text=label(row)).grid(row=0, column=column, padx=6, pady=(8, 4))
        for line, picture in enumerate((preview(row, size), photo(row, size)), 1):
            if picture is None:
                ttk.Label(win, text='\u2013').grid(row=line, column=column, padx=6, pady=4)
                continue
            win.pictures.append(ImageTk.PhotoImage(picture, master=win))
            ttk.Label(win, image=win.pictures[-1]).grid(row=line, column=column, padx=6, pady=4)
    win.bind('<Escape>', lambda _: win.destroy())
    return win
