"""Pick the second beard donor by picture: the donors that carry a beard of their own, as small front views.

"Suggestions" looks through the hair suggestions; moustache, chin beard and full beard come from the whole face stock,
which is searched once (only new heads are read later).  "Matches the photo" recognises the kind of beard in the photo
and shows those donors of the searched stock."""
import threading
import tkinter as tk
from tkinter import ttk

SHOWN = 30          # pictures per page
LOOKED_AT = 400     # suggestions read at most
COLUMNS = 5
SIZE = 320          # render size; the middle with chin and cheeks is shown
KINDS = ('photo', 'suggested', 'moustache', 'chin', 'full')


class BeardPicker:
    def __init__(self, app, parent, donors, folder_of, reference, chosen, roots=(), photo=''):
        """donors: suggested IDs in order; folder_of(id) -> head folder or None; reference: a head folder the
        landmarks are taken from; chosen(id) is called with the pick ('' for no second beard); roots: face folders;
        photo: the player's photo ('' leaves out "Matches the photo")."""
        self.app, self.chosen, self.roots, self.reference = app, chosen, list(roots), reference
        self.donors, self.folder_of = list(donors)[:LOOKED_AT], folder_of
        self.found, self.job, self.stopped, self.scanning, self.rest = 0, 0, False, False, []
        self.photo, self.features, self.photo_kind = photo, None, None
        t = app.t
        self.win = win = tk.Toplevel(parent)
        win.title(t('beard_pick'))
        win.transient(parent)
        top = ttk.Frame(win, padding=(6, 6, 6, 0))
        top.pack(fill='x')
        from faceforge.hair_beard import load_index
        self.kind = tk.StringVar(value='photo' if photo and load_index() else 'suggested')
        for kind in KINDS if photo else KINDS[1:]:
            ttk.Radiobutton(top, text=t('beard_kind_' + kind), variable=self.kind, value=kind,
                            command=self.show).pack(side='left', padx=(0, 10))
        self.scan_button = ttk.Button(top, text=t('beard_search'), command=self.search)
        self.scan_button.pack(side='right')
        self.status = ttk.Label(win, padding=6)
        self.status.pack(anchor='w')
        self.canvas = canvas = tk.Canvas(win, width=COLUMNS * 174, height=520, highlightthickness=0)
        bar = ttk.Scrollbar(win, orient='vertical', command=canvas.yview)
        self.grid = ttk.Frame(canvas)
        canvas.create_window(0, 0, window=self.grid, anchor='nw')
        self.grid.bind('<Configure>', lambda _: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.configure(yscrollcommand=bar.set)
        win.bind('<MouseWheel>', lambda e: canvas.yview_scroll(-e.delta // 120, 'units'))
        bottom = ttk.Frame(win, padding=6)
        bottom.pack(side='bottom', fill='x')
        ttk.Button(bottom, text=t('beard_pick_clear'), command=lambda: self.pick('')).pack(side='left')
        self.more = ttk.Button(bottom, text=t('beard_more'), command=self.page)
        self.more.pack(side='right')
        bar.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        win.bind('<Destroy>', self.close)
        self.show()

    def close(self, event):
        if event.widget is self.win:
            self.stopped = True

    def pick(self, donor):
        self.chosen(donor)
        self.win.destroy()

    def alive(self, job):
        return not self.stopped and job == self.job and self.win.winfo_exists()

    def show(self):
        """Start the chosen list from the top."""
        self.job += 1
        self.found, self.photo_kind = 0, None
        for child in self.grid.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)
        kind = self.kind.get()
        self.scan_button.state(['disabled' if self.scanning or kind == 'suggested' or not self.roots else '!disabled'])
        if kind == 'photo':
            self.rest = []
            self.more.state(['disabled'])
            if not self.scanning:
                self.status.configure(text=self.app.t('pv_wait'))
            threading.Thread(target=self.match, args=(self.job,), daemon=True).start()
            return
        if kind == 'suggested':
            self.rest = [(donor, None) for donor in self.donors]
        else:
            from faceforge.hair_beard import load_index, select
            self.rest = select(load_index(), kind, self.roots)
        if not self.rest and kind != 'suggested':
            self.more.state(['disabled'])
            self.status.configure(text=self.app.t('beard_need_search'))
            return
        self.page()

    def match(self, job):
        """Recognise the beard in the photo (once) and list the donors with such a beard."""
        try:
            from faceforge.hair_beard import load_index, select_for_photo
            if self.features is None:
                import numpy as np
                from faceforge.hairmatch import photo_features
                from faceforge.photo_compare import load_photo
                self.features = photo_features(np.asarray(load_photo(self.photo)))
            kind, donors = select_for_photo(load_index(), self.features, self.roots)
        except Exception as error:                                     # noqa: BLE001 (shown in the window)
            self.app.q.put(('call', lambda text=str(error): self.done(job, text)))
        else:
            self.app.q.put(('call', lambda: self.matched(job, kind, donors)))

    def matched(self, job, kind, donors):
        if not self.alive(job):
            return
        self.photo_kind, self.rest = kind, donors
        if donors:
            self.page()
        elif not self.scanning:
            self.status.configure(text=self.app.t('beard_photo_none') if kind is None else
                                  self.recognised() + self.app.t('beard_need_search'))

    def recognised(self):
        """'On the photo: full beard. ' in front of the status, only for "Matches the photo"."""
        if self.photo_kind is None:
            return ''
        t = self.app.t
        return t('beard_photo_found', kind=t('beard_kind_' + self.photo_kind)) + ' '

    def page(self):
        self.more.state(['disabled'])
        if not self.scanning:
            self.status.configure(text=self.app.t('pv_wait'))
        threading.Thread(target=self.render, args=(self.job, self.kind.get() == 'suggested'), daemon=True).start()

    def render(self, job, check):
        try:
            from faceforge.hair_beard import MINIMUM, beard_size, fits, skin_layout
            from faceforge.head import Head
            layout = skin_layout(self.reference)
            if check:
                from faceforge.hairmatch import reference_uvs
                ref_uv = reference_uvs(self.reference)
            shown = 0
            while self.rest and shown < SHOWN and job == self.job and not self.stopped:
                donor, folders = self.rest.pop(0)
                folders = folders or [f for f in [self.folder_of(donor)] if f]
                folder = next((f for f in folders if fits(f, layout)), None)      # other layouts cannot be used
                if folder is None or check and beard_size(folder, ref_uv) < MINIMUM:
                    continue
                try:
                    image = Head(folder).render(SIZE, hair_layers=6)['image']
                except Exception:                                      # noqa: BLE001 (no picture: skip the donor)
                    continue
                shown += 1
                self.app.q.put(('call', lambda d=donor, f=folder, i=image: self.add(job, d, f, i)))
        except Exception as error:                                     # noqa: BLE001 (shown in the window)
            self.app.q.put(('call', lambda text=str(error): self.done(job, text)))
        else:
            self.app.q.put(('call', lambda: self.done(job)))

    def add(self, job, donor, folder, image):
        if not self.alive(job):
            return
        from PIL import Image, ImageTk
        picture = Image.fromarray(image).crop((SIZE // 4, SIZE // 4, SIZE * 3 // 4, SIZE * 3 // 4))
        photo = ImageTk.PhotoImage(picture.resize((160, 160), Image.LANCZOS))
        # a head from the whole stock is passed on as its folder: its ID alone may name another pack's head
        value = donor if self.kind.get() == 'suggested' else folder
        button = ttk.Button(self.grid, image=photo, text=donor, compound='top', command=lambda: self.pick(value))
        button.image = photo
        button.grid(row=self.found // COLUMNS, column=self.found % COLUMNS, padx=2, pady=2)
        self.found += 1

    def done(self, job, error=None):
        if not self.alive(job):
            return
        t = self.app.t
        self.more.state(['!disabled' if self.rest else 'disabled'])
        if not self.scanning:
            self.status.configure(text=error or self.recognised() + t('beard_pick_hint' if self.found else
                                                                                 'beard_pick_none'))

    def search(self):
        """Read the heads of the face folders that are not known yet."""
        self.scanning = True
        self.scan_button.state(['disabled'])
        self.status.configure(text=self.app.t('pv_wait'))
        threading.Thread(target=self.index, daemon=True).start()

    def index(self):
        def progress(number, total):
            self.app.q.put(('call', lambda: self.progress(number, total)))
        try:
            from faceforge.hair_beard import update_index
            from faceforge.hairmatch import reference_uvs
            update_index(self.roots, reference_uvs(self.reference), progress=progress,
                         cancelled=lambda: self.stopped)
        except Exception as error:                                     # noqa: BLE001 (shown in the window)
            self.app.q.put(('call', lambda text=str(error): self.searched(text)))
        else:
            self.app.q.put(('call', self.searched))

    def progress(self, number, total):
        if not self.stopped and self.win.winfo_exists():
            self.status.configure(text=self.app.t('beard_searching', n=number, total=total))

    def searched(self, error=None):
        self.scanning = False
        if self.stopped or not self.win.winfo_exists():
            return
        self.show()
        if error:
            self.status.configure(text=error)
