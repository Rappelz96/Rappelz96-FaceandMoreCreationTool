"""Miniface Studio window: stored miniface next to a new framing of a photo, zoom/shift, save with backup."""
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from . import miniface_studio as ms


class MinifaceStudio:
    SHOW = 256

    def __init__(self, parent, translate, faces_root, pid):
        self.t = translate
        self.path = ms.miniface_path(faces_root, pid)
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('mini_title', id=pid))
        self.win.transient(parent)
        self.photo = self.alpha = self.landmarks = None
        self.new_image = None
        self.jobs = queue.Queue()
        body = ttk.Frame(self.win, padding=8)
        body.pack(fill='both', expand=True)
        for column, key in enumerate(('mini_current', 'mini_new')):
            ttk.Label(body, text=self.t(key)).grid(row=0, column=column)
        self.cur_label = ttk.Label(body)
        self.cur_label.grid(row=1, column=0, padx=6, pady=4)
        self.new_label = ttk.Label(body)
        self.new_label.grid(row=1, column=1, padx=6, pady=4)
        controls = ttk.Frame(body)
        controls.grid(row=2, column=0, columnspan=2, sticky='ew', pady=4)
        self.vars = {}
        for row, (key, low, high, start) in enumerate((('mini_zoom', *ms.ZOOM, 1.0), ('mini_dx', *ms.SHIFT, 0.0),
                                                       ('mini_dy', *ms.SHIFT, 0.0))):
            ttk.Label(controls, text=self.t(key)).grid(row=row, column=0, sticky='w')
            var = tk.DoubleVar(value=start)
            self.vars[key] = var
            ttk.Scale(controls, from_=low, to=high, variable=var, length=240,
                      command=lambda _v: self.render()).grid(row=row, column=1, padx=6)
        buttons = ttk.Frame(body)
        buttons.grid(row=3, column=0, columnspan=2, sticky='ew')
        ttk.Button(buttons, text=self.t('mini_photo'), command=self.choose_photo).pack(side='left')
        self.save_button = ttk.Button(buttons, text=self.t('mini_save'), command=self.save, state='disabled')
        self.save_button.pack(side='right')
        self.status = ttk.Label(body, text=self.t('mini_note'), wraplength=540, justify='left', foreground='#888888')
        self.status.grid(row=4, column=0, columnspan=2, sticky='w', pady=(6, 0))
        self.show_current()
        self.win.after(150, self.poll)
        from .window_memory import remember
        remember(self.win, 'miniface_studio', size=False)

    def show(self, label, image):
        shown = ms.on_checkerboard(image).resize((self.SHOW, self.SHOW))
        photo = ImageTk.PhotoImage(shown, master=self.win)
        label.configure(image=photo)
        label.photo = photo

    def show_current(self):
        image = ms.read_miniface(self.path)
        if image is None:
            self.cur_label.configure(text=self.t('mini_none'), image='')
        else:
            self.show(self.cur_label, image)

    def choose_photo(self):
        name = filedialog.askopenfilename(parent=self.win, filetypes=[('Images', '*.jpg *.jpeg *.png *.webp *.bmp')])
        if not name:
            return
        self.status.configure(text=self.t('mini_working'))
        self.save_button.configure(state='disabled')
        threading.Thread(target=self.analyse, args=(name,), daemon=True).start()

    def analyse(self, name):
        try:
            import numpy as np
            from . import landmarks
            from .exports import cutout
            photo = np.asarray(Image.open(name).convert('RGB'))
            found = landmarks.detect_any(photo)
            if found is None:
                raise ValueError(self.t('mini_nofaces'))
            self.jobs.put(('ok', photo, found, cutout(photo)))
        except Exception as error:
            self.jobs.put(('error', str(error)))

    def poll(self):
        try:
            while True:
                item = self.jobs.get_nowait()
                if item[0] == 'ok':
                    self.photo, self.landmarks, self.alpha = item[1:]
                    self.status.configure(text=self.t('mini_note'))
                    self.render()
                else:
                    self.status.configure(text=item[1])
        except queue.Empty:
            pass
        if self.win.winfo_exists():
            self.win.after(150, self.poll)

    def render(self):
        if self.photo is None:
            return
        self.new_image = ms.frame(self.photo, self.landmarks, self.alpha, self.vars['mini_zoom'].get(),
                                  self.vars['mini_dx'].get(), self.vars['mini_dy'].get())
        self.show(self.new_label, self.new_image)
        self.save_button.configure(state='normal')

    def save(self):
        if self.new_image is None:
            return
        try:
            path, backup = ms.save(self.new_image, self.path)
        except Exception as error:
            messagebox.showerror(self.t('mini_title', id=''), str(error), parent=self.win)
            return
        self.show_current()
        text = self.t('mini_saved', p=str(path)) + (('\n' + self.t('mini_backup', p=Path(backup).name)) if backup else '')
        messagebox.showinfo(self.t('mini_title', id=''), text, parent=self.win)
