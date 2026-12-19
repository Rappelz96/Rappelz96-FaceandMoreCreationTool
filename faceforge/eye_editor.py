"""Safe editor for the eye controls stored in a native PES face.fpk."""
import math
import os
import shutil
import tempfile
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

from pesfmt import FaceDiff, FaceDiffError, Fpk


class EyeEditor:
    SCALE_RANGE = (0.50, 1.50)
    ROTATION_RANGE = (-15.0, 15.0)
    POSITION_RANGE = (-0.05, 0.05)

    def __init__(self, parent, translate, fpk_path, on_saved=None):
        self.t = translate
        self.path = Path(fpk_path)
        self.on_saved = on_saved or (lambda: None)
        archive = Fpk.from_bytes(self.path.read_bytes())
        self.original = FaceDiff(archive.get('face_diff.bin'))

        self.win = tk.Toplevel(parent)
        self.win.title(self.t('eye_editor'))
        from .ui_style import apply_window_size
        apply_window_size(self.win, '760x610', center=True)
        self.win.transient(parent)
        body = ttk.Frame(self.win, padding=10)
        body.pack(fill='both', expand=True)
        self.variables = {}

        ttk.Label(body, text=self.t('eye_intro'), wraplength=700,
                  justify='left').pack(fill='x', pady=(0, 10))

        scale_box = ttk.LabelFrame(body, text=self.t('eye_scale'), padding=8)
        scale_box.pack(fill='x', pady=(0, 8))
        for column, axis in enumerate(('x', 'y', 'z')):
            self._field(scale_box, column, axis.upper(), f'scale_{axis}',
                        self.original.eye_scale[column], *self.SCALE_RANGE, 0.01)

        eyes = ttk.Frame(body)
        eyes.pack(fill='both', expand=True)
        eyes.columnconfigure(0, weight=1)
        eyes.columnconfigure(1, weight=1)
        self._eye_box(eyes, 0, 'right', self.original.right_eye_rotation,
                      self.original.right_eye_position)
        self._eye_box(eyes, 1, 'left', self.original.left_eye_rotation,
                      self.original.left_eye_position)

        buttons = ttk.Frame(body)
        buttons.pack(fill='x', pady=(10, 0))
        ttk.Button(buttons, text=self.t('eye_reset'), command=self.reset).pack(side='left')
        ttk.Button(buttons, text=self.t('eye_close'), command=self.win.destroy).pack(side='right')
        ttk.Button(buttons, text=self.t('save'), command=self.save,
                   style='Accent.TButton').pack(side='right', padx=6)
        self.win.bind('<Escape>', lambda _event: self.win.destroy())
        self.win.bind('<Control-s>', lambda _event: self.save())

    def _field(self, parent, column, label, key, value, low, high, increment):
        cell = ttk.Frame(parent)
        cell.grid(row=0, column=column, sticky='ew', padx=4)
        ttk.Label(cell, text=label).pack(anchor='w')
        variable = tk.StringVar(self.win, value=f'{value:.6g}')
        self.variables[key] = variable
        ttk.Spinbox(cell, textvariable=variable, from_=low, to=high,
                    increment=increment, width=11, justify='right').pack(fill='x', pady=(2, 0))

    def _eye_box(self, parent, column, side, rotation, position):
        box = ttk.LabelFrame(parent, text=self.t('eye_' + side), padding=8)
        box.grid(row=0, column=column, sticky='nsew', padx=(0, 4) if column == 0 else (4, 0))
        ttk.Label(box, text=self.t('eye_rotation')).grid(row=0, column=0, columnspan=2, sticky='w')
        for index, (axis, label) in enumerate((
                ('vertical', self.t('eye_vertical')),
                ('horizontal', self.t('eye_horizontal'))), 1):
            ttk.Label(box, text=label).grid(row=index, column=0, sticky='w', padx=(0, 6), pady=2)
            variable = tk.StringVar(self.win, value=f'{rotation[index - 1]:.6g}')
            self.variables[f'{side}_rotation_{axis}'] = variable
            ttk.Spinbox(box, textvariable=variable, from_=self.ROTATION_RANGE[0],
                        to=self.ROTATION_RANGE[1], increment=0.1, width=11,
                        justify='right').grid(row=index, column=1, sticky='ew', pady=2)

        ttk.Separator(box).grid(row=3, column=0, columnspan=2, sticky='ew', pady=7)
        ttk.Label(box, text=self.t('eye_position')).grid(row=4, column=0, columnspan=2, sticky='w')
        for index, axis in enumerate(('x', 'y', 'z'), 5):
            ttk.Label(box, text=axis.upper()).grid(row=index, column=0, sticky='w', padx=(0, 6), pady=2)
            variable = tk.StringVar(self.win, value=f'{position[index - 5]:.7f}')
            self.variables[f'{side}_position_{axis}'] = variable
            ttk.Spinbox(box, textvariable=variable, from_=self.POSITION_RANGE[0],
                        to=self.POSITION_RANGE[1], increment=0.0005, width=11,
                        justify='right').grid(row=index, column=1, sticky='ew', pady=2)
        box.columnconfigure(1, weight=1)

    def reset(self):
        for axis, value in zip(('x', 'y', 'z'), self.original.eye_scale):
            self.variables[f'scale_{axis}'].set(f'{value:.6g}')
        for side in ('right', 'left'):
            rotation = (self.original.right_eye_rotation if side == 'right'
                        else self.original.left_eye_rotation)
            position = (self.original.right_eye_position if side == 'right'
                        else self.original.left_eye_position)
            for axis, value in zip(('vertical', 'horizontal'), rotation[:2]):
                self.variables[f'{side}_rotation_{axis}'].set(f'{value:.6g}')
            for axis, value in zip(('x', 'y', 'z'), position):
                self.variables[f'{side}_position_{axis}'].set(f'{value:.7f}')

    def _number(self, key, limits, label):
        try:
            value = float(self.variables[key].get().strip().replace(',', '.'))
        except (ValueError, tk.TclError):
            raise ValueError(self.t('eye_invalid_number', label=label)) from None
        if not math.isfinite(value) or not limits[0] <= value <= limits[1]:
            raise ValueError(self.t('eye_value_range', label=label,
                                    low=limits[0], high=limits[1]))
        return value

    def _backup_path(self):
        # Keep backups beside the face folder, not inside #Win where the game pack
        # inventory could mistake them for native package members.
        backup_dir = (self.path.parent.parent / 'FaceForge-backups'
                      if self.path.parent.name.casefold() == '#win'
                      else self.path.parent / 'FaceForge-backups')
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime('%Y%m%d-%H%M%S')
        candidate = backup_dir / f'{self.path.name}.{stamp}.bak'
        counter = 1
        while candidate.exists():
            candidate = backup_dir / f'{self.path.name}.{stamp}.{counter}.bak'
            counter += 1
        return candidate

    def save(self):
        try:
            scale = tuple(self._number(f'scale_{axis}', self.SCALE_RANGE,
                                       f'{self.t("eye_scale")} {axis.upper()}')
                          for axis in ('x', 'y', 'z'))
            diff = FaceDiff(self.original.to_bytes())
            diff.eye_scale = scale
            for side in ('right', 'left'):
                side_label = self.t('eye_' + side)
                vertical_label = self.t('eye_vertical')
                horizontal_label = self.t('eye_horizontal')
                vertical = self._number(f'{side}_rotation_vertical', self.ROTATION_RANGE,
                                        f'{side_label} · {vertical_label}')
                horizontal = self._number(f'{side}_rotation_horizontal', self.ROTATION_RANGE,
                                          f'{side_label} · {horizontal_label}')
                position = tuple(self._number(f'{side}_position_{axis}', self.POSITION_RANGE,
                                              f'{side_label} · {axis.upper()}')
                                 for axis in ('x', 'y', 'z'))
                diff.set_eye_rotation_xy(side, vertical, horizontal)
                if side == 'right':
                    diff.right_eye_position = position
                else:
                    diff.left_eye_position = position

            if diff.to_bytes() == self.original.to_bytes():
                messagebox.showinfo(self.t('eye_editor'), self.t('eye_unchanged'), parent=self.win)
                return
            archive = Fpk.from_bytes(self.path.read_bytes())
            archive.set('face_diff.bin', diff.to_bytes())
            payload = archive.to_bytes()
            verified = Fpk.from_bytes(payload)
            FaceDiff(verified.get('face_diff.bin'))

            fd, temporary_name = tempfile.mkstemp(prefix=self.path.name + '.', suffix='.tmp',
                                                  dir=str(self.path.parent))
            try:
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(payload)
                    stream.flush()
                    os.fsync(stream.fileno())
                backup = self._backup_path()
                shutil.copy2(self.path, backup)
                os.replace(temporary_name, self.path)
            finally:
                if os.path.exists(temporary_name):
                    os.unlink(temporary_name)
        except (OSError, KeyError, ValueError, FaceDiffError) as error:
            messagebox.showerror(self.t('eye_editor'), self.t('eye_save_error', error=str(error)),
                                 parent=self.win)
            return

        self.original = diff
        self.on_saved()
        messagebox.showinfo(self.t('eye_editor'),
                            self.t('eye_saved', backup=str(backup)), parent=self.win)
