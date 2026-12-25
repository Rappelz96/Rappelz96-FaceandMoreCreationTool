"""Pick the second beard donor by picture: the donors that carry a beard of their own, as small front views."""
import threading
import tkinter as tk
from tkinter import ttk

SHOWN = 30          # pictures at most
LOOKED_AT = 400     # donors read at most
COLUMNS = 5
SIZE = 320          # render size; the middle with chin and cheeks is shown


class BeardPicker:
    def __init__(self, app, parent, donors, folder_of, reference, chosen):
        """donors: IDs in the order to look at them; folder_of(id) -> head folder or None; reference: a head folder
        the landmarks are taken from; chosen(id) is called with the pick ('' for no second beard)."""
        self.app, self.chosen, self.found, self.stopped = app, chosen, 0, False
        t = app.t
        self.win = win = tk.Toplevel(parent)
        win.title(t('beard_pick'))
        win.transient(parent)
        self.status = ttk.Label(win, text=t('pv_wait'), padding=6)
        self.status.pack(anchor='w')
        canvas = tk.Canvas(win, width=COLUMNS * 174, height=520, highlightthickness=0)
        bar = ttk.Scrollbar(win, orient='vertical', command=canvas.yview)
        self.grid = ttk.Frame(canvas)
        canvas.create_window(0, 0, window=self.grid, anchor='nw')
        self.grid.bind('<Configure>', lambda _: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.configure(yscrollcommand=bar.set)
        win.bind('<MouseWheel>', lambda e: canvas.yview_scroll(-e.delta // 120, 'units'))
        ttk.Button(win, text=t('beard_pick_clear'), command=lambda: self.pick('')).pack(side='bottom', anchor='w',
                                                                                       padx=6, pady=6)
        bar.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        win.bind('<Destroy>', self.close)
        threading.Thread(target=self.scan, args=(list(donors)[:LOOKED_AT], folder_of, reference),
                         daemon=True).start()

    def close(self, event):
        if event.widget is self.win:
            self.stopped = True

    def pick(self, donor):
        self.chosen(donor)
        self.win.destroy()

    def scan(self, donors, folder_of, reference):
        try:
            from faceforge.hair_beard import MINIMUM, beard_size
            from faceforge.hairmatch import reference_uvs
            from faceforge.head import Head
            ref_uv = reference_uvs(reference)
            found = 0
            for donor in donors:
                if self.stopped or found >= SHOWN:
                    break
                folder = folder_of(donor)
                if folder is None or beard_size(folder, ref_uv) < MINIMUM:
                    continue
                try:
                    image = Head(folder).render(SIZE, hair_layers=6)['image']
                except Exception:                                      # noqa: BLE001 (no picture: skip the donor)
                    continue
                found += 1
                self.app.q.put(('call', lambda d=donor, i=image: self.add(d, i)))
        except Exception as error:                                     # noqa: BLE001 (shown in the window)
            self.app.q.put(('call', lambda text=str(error): self.done(text)))
        else:
            self.app.q.put(('call', lambda: self.done()))

    def add(self, donor, image):
        if self.stopped or not self.win.winfo_exists():
            return
        from PIL import Image, ImageTk
        picture = Image.fromarray(image).crop((SIZE // 4, SIZE // 4, SIZE * 3 // 4, SIZE * 3 // 4))
        photo = ImageTk.PhotoImage(picture.resize((160, 160), Image.LANCZOS))
        button = ttk.Button(self.grid, image=photo, text=donor, compound='top', command=lambda: self.pick(donor))
        button.image = photo
        button.grid(row=self.found // COLUMNS, column=self.found % COLUMNS, padx=2, pady=2)
        self.found += 1

    def done(self, error=None):
        if self.stopped or not self.win.winfo_exists():
            return
        t = self.app.t
        self.status.configure(text=error or (t('beard_pick_hint') if self.found else t('beard_pick_none')))
