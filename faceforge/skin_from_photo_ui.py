"""'Skin from photo' command: pick a photo and a new folder; the skin of the opened face is rebuilt from the photo into a
copy (shape, hair and eyes stay), and the colour distances to the photo before/after are shown."""
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog

PHOTO_TYPES = [('Photo', '*.jpg *.jpeg *.png *.webp *.bmp'), ('*', '*.*')]


def run(parent, translate, face_dir, status=None, on_done=None):
    """Ask for photo and destination, work in a thread, report in a message box and call on_done(copy folder), e.g. to
    open the copy.  Returns the thread (or None)."""
    from . import skin_from_photo as sp
    photo = filedialog.askopenfilename(parent=parent, title=translate('sfp_pick_photo'), filetypes=PHOTO_TYPES)
    if not photo:
        return None
    destination = filedialog.askdirectory(parent=parent, title=translate('sfp_pick_dest'), mustexist=False)
    if not destination:
        return None
    percent = simpledialog.askinteger(translate('sfp_btn'), translate('sfp_blend'), parent=parent, initialvalue=100,
                                      minvalue=0, maxvalue=100)
    if percent is None:
        return None
    results = queue.Queue()

    def work():
        try:
            written = sp.apply_photo_skin(face_dir, photo, Path(destination) / Path(face_dir).name,
                                         blend=percent / 100.0)
            results.put(('ok', sp.compare(face_dir, Path(destination) / Path(face_dir).name, photo), written))
        except Exception as error:                                   # noqa: BLE001 (shown to the user)
            results.put(('error', str(error), None))

    def poll():
        try:
            kind, data, _written = results.get_nowait()
        except queue.Empty:
            parent.after(400, poll)
            return
        if status is not None:
            status.configure(text='')
        if kind == 'error':
            messagebox.showerror(translate('sfp_btn'), data, parent=parent)
            return
        before, after = data.get('before', {}), data.get('after', {})
        a, b = before.get('skin'), after.get('skin')
        messagebox.showinfo(translate('sfp_btn'), translate(
            'sfp_done', path=str(Path(destination) / Path(face_dir).name),
            a='?' if a is None else f'{a:.1f}', b='?' if b is None else f'{b:.1f}'), parent=parent)
        if on_done is not None:
            on_done(str(Path(destination) / Path(face_dir).name))

    if status is not None:
        status.configure(text=translate('sfp_working'))
    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    parent.after(400, poll)
    return thread
