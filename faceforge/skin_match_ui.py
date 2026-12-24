"""Window 'Match skin': pick the steps, preview before/after on the 3D head, write the result into a copy."""
import shutil
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import ImageTk

from . import asset_catalog as catalog
from . import hairmatch, skin_match

SIZE = 360


class SkinMatchWindow:
    def __init__(self, parent, translate, face_dir):
        self.t, self.face_dir = translate, Path(face_dir)
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('sm_title'))
        self.win.transient(parent)
        self.before_photo = self.after_photo = None
        self.showing_after = True
        self.ref_uv = None
        side = ttk.Frame(self.win, padding=8)
        side.pack(side='left', fill='y')
        self.vars = {}
        from . import photo_compare
        self.photo_rgb = None
        photo = photo_compare.photo_of(self.face_dir)
        if photo is not None:
            self.photo_rgb = photo_compare.photo_skin(photo)
        for step in skin_match.STEPS:
            self.vars[step] = tk.BooleanVar(value=step != 'photo' or self.photo_rgb is not None)
            check = ttk.Checkbutton(side, text=self.t('sm_' + step), variable=self.vars[step],
                                    command=self.steps_changed)
            check.pack(anchor='w', pady=2)
            if step == 'photo' and self.photo_rgb is None:
                check.configure(state='disabled')
        heading = ttk.Label(side, text=self.t('sm_wrinkles') + ': 0')
        heading.pack(anchor='w', pady=(8, 0))
        self.age = tk.DoubleVar(value=0)

        def moved(_value):
            heading.configure(text=f"{self.t('sm_wrinkles')}: {self.age.get():.0f}")
            self.steps_changed()
        ttk.Scale(side, from_=0, to=100, variable=self.age, command=moved).pack(fill='x')
        self.relief = tk.BooleanVar(value=False)
        ttk.Checkbutton(side, text=self.t('sm_relief'), variable=self.relief).pack(anchor='w')
        ttk.Button(side, text=self.t('sm_preview'), command=self.preview).pack(fill='x', pady=(10, 2))
        self.toggle = ttk.Button(side, text=self.t('hs_toggle'), command=self.toggle_view, state='disabled')
        self.toggle.pack(fill='x', pady=2)
        ttk.Button(side, text=self.t('sm_write'), style='Accent.TButton', command=self.write).pack(fill='x', pady=2)
        self.info = ttk.Label(side, text='', wraplength=300, justify='left')
        self.info.pack(fill='x', pady=6)
        ttk.Label(side, text=self.t('sm_note'), wraplength=300, justify='left', foreground='#888888').pack(fill='x')
        self.view = tk.Label(self.win, width=48, height=22, relief='sunken')
        self.view.pack(side='left', padx=8, pady=8)
        from .window_memory import remember
        remember(self.win, 'skin_match', size=False)

    def steps(self):
        return tuple(step for step in skin_match.STEPS if self.vars[step].get())

    def steps_changed(self):
        self.before_photo = self.after_photo = None
        self.toggle.configure(state='disabled')

    def ref(self):
        if self.ref_uv is None:
            self.ref_uv = hairmatch.reference_uvs(str(self.face_dir))
        return self.ref_uv

    def describe(self, info):
        parts = []
        if 'tone' in info:
            parts.append(self.t('sm_info_tone', a=info['tone']['before'], b=info['tone']['after']))
        if 'shine' in info and info['shine']['changed'] >= 1.0:
            parts.append(self.t('sm_info_shine', a=round(info['shine']['changed'])))
        return '\n'.join(parts)

    def preview(self):
        steps = self.steps()
        if not steps and not self.age.get():
            return
        self.win.configure(cursor='watch')
        self.info.configure(text=self.t('hs_working'))
        self.win.update_idletasks()
        scratch = Path(tempfile.mkdtemp(prefix='faceforge-skinmatch-ui-'))
        try:
            try:
                folder, info = skin_match.write_copy(self.face_dir, scratch / self.face_dir.name, steps, self.ref(), self.photo_rgb,
                                                    self.age.get() / 100)
            except skin_match.SkinMatchError as error:
                self.info.configure(text=self.t('sm_nothing') if str(error) == 'nothing'
                                    else self.t('sm_problem', e=str(error)))
                return
            before = catalog.donor_thumbnail(self.face_dir, SIZE, scratch / 'before')
            after = catalog.donor_thumbnail(folder, SIZE, scratch / 'after')
            self.before_photo = ImageTk.PhotoImage(before.convert('RGBA'), master=self.win) if before else None
            self.after_photo = ImageTk.PhotoImage(after.convert('RGBA'), master=self.win) if after else None
            self.showing_after = True
            self.toggle.configure(state='normal' if self.before_photo and self.after_photo else 'disabled')
            self.show()
            self.info.configure(text=self.describe(info))
        except Exception as error:  # noqa: BLE001 (show any failure in the window)
            self.info.configure(text=self.t('sm_problem', e=str(error)))
        finally:
            self.win.configure(cursor='')
            shutil.rmtree(scratch, ignore_errors=True)

    def toggle_view(self):
        self.showing_after = not self.showing_after
        self.show()

    def show(self):
        photo = self.after_photo if self.showing_after else self.before_photo
        if photo is not None:
            self.view.configure(image=photo, width=photo.width(), height=photo.height())

    def write(self):
        steps = self.steps()
        if not steps and not self.age.get():
            return
        folder = filedialog.askdirectory(parent=self.win, title=self.t('tex_import_to'))
        if not folder:
            return
        destination = Path(folder) / self.face_dir.name
        self.win.configure(cursor='watch')
        self.win.update_idletasks()
        try:
            _, info = skin_match.write_copy(self.face_dir, destination, steps, self.ref(), self.photo_rgb,
                                            self.age.get() / 100, self.relief.get())
            done = self.t('hs_done', p=str(destination))
            if info.get('relief') is False:
                done += '\n' + self.t('sm_relief_no')
            messagebox.showinfo(self.t('sm_title'), done, parent=self.win)
        except skin_match.SkinMatchError as error:
            messagebox.showinfo(self.t('sm_title'), self.t('sm_nothing') if str(error) == 'nothing'
                                else self.t('sm_problem', e=str(error)), parent=self.win)
        except Exception as error:  # noqa: BLE001
            messagebox.showerror(self.t('sm_title'), self.t('sm_problem', e=str(error)), parent=self.win)
        finally:
            self.win.configure(cursor='')
