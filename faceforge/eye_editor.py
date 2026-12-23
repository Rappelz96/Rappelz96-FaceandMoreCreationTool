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
from .editor import History
from . import eye_model
from .eye_model import EyeState


class EyeEditor:
    SCALE_RANGE = eye_model.SCALE_RANGE
    ROTATION_RANGE = eye_model.ROTATION_RANGE
    POSITION_RANGE = eye_model.POSITION_RANGE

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
        from .ui_style import keep_on_screen, scroll_column
        body = ttk.Frame(scroll_column(self.win, fill='both', expand=True), padding=10)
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

        tools = ttk.Frame(body)
        tools.pack(fill='x', pady=(8, 0))
        self.link = tk.BooleanVar(self.win, value=False)
        ttk.Checkbutton(tools, text=self.t('eye_link'), variable=self.link,
                        command=self._link_changed).pack(side='left')
        ttk.Button(tools, text=self.t('eye_view_btn'), command=self.open_views).pack(side='right', padx=(4, 0))
        ttk.Button(tools, text=self.t('eye_average'),
                   command=lambda: self._edit(lambda s: s.average())).pack(side='right')
        ttk.Button(tools, text=self.t('eye_mirror_lr'),
                   command=lambda: self._edit(lambda s: s.mirror_from('left'))).pack(side='right', padx=4)
        ttk.Button(tools, text=self.t('eye_mirror_rl'),
                   command=lambda: self._edit(lambda s: s.mirror_from('right'))).pack(side='right')
        ttk.Label(body, text=self.t('eye_axis_note'), wraplength=700, justify='left',
                  foreground='#888888').pack(fill='x', pady=(6, 0))
        diag = ttk.LabelFrame(body, text=self.t('eye_diag'), padding=6)
        diag.pack(fill='x', pady=(8, 0))
        self.diag_text = tk.StringVar(self.win)
        ttk.Label(diag, textvariable=self.diag_text, justify='left', wraplength=700).pack(fill='x')
        ttk.Label(diag, text=self.t('eye_diag_note'), wraplength=700, justify='left',
                  foreground='#888888').pack(fill='x', pady=(4, 0))

        buttons = ttk.Frame(body)
        buttons.pack(fill='x', pady=(10, 0))
        ttk.Button(buttons, text=self.t('eye_reset'), command=self.reset).pack(side='left')
        ttk.Button(buttons, text=self.t('eye_undo'), command=self.undo).pack(side='left', padx=(6, 0))
        ttk.Button(buttons, text=self.t('eye_redo'), command=self.redo).pack(side='left', padx=6)
        ttk.Button(buttons, text=self.t('eye_close'), command=self.win.destroy).pack(side='right')
        ttk.Button(buttons, text=self.t('save'), command=self.save,
                   style='Accent.TButton').pack(side='right', padx=6)
        self.win.bind('<Escape>', lambda _event: self.win.destroy())
        self.win.bind('<Control-s>', lambda _event: self.save())
        self.win.bind('<Control-z>', lambda _event: self.undo())
        self.win.bind('<Control-y>', lambda _event: self.redo())
        keep_on_screen(self.win)
        self.history = History(EyeState.from_diff(self.original))
        self._writing = False
        for variable in self.variables.values():
            variable.trace_add('write', lambda *_: self._typed())
        self._refresh_diag(self.history.current)
        from .window_memory import remember
        remember(self.win, 'eye_editor')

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
            ttk.Label(box, text=self.t('eye_axis_' + axis)).grid(row=index, column=0, sticky='w', padx=(0, 6), pady=2)
            variable = tk.StringVar(self.win, value=f'{position[index - 5]:.7f}')
            self.variables[f'{side}_position_{axis}'] = variable
            ttk.Spinbox(box, textvariable=variable, from_=self.POSITION_RANGE[0],
                        to=self.POSITION_RANGE[1], increment=0.005, width=11,
                        justify='right').grid(row=index, column=1, sticky='ew', pady=2)
        box.columnconfigure(1, weight=1)

    def reset(self):
        self._edit(lambda _s: EyeState.from_diff(self.original))

    # ---- state <-> fields
    def _read_state(self):
        scale = tuple(self._number(f'scale_{a}', self.SCALE_RANGE, f'{self.t("eye_scale")} {a.upper()}')
                      for a in ('x', 'y', 'z'))
        parts = {}
        for side in ('right', 'left'):
            label = self.t('eye_' + side)
            parts[side + '_rotation'] = (
                self._number(f'{side}_rotation_vertical', self.ROTATION_RANGE,
                             f'{label} · {self.t("eye_vertical")}'),
                self._number(f'{side}_rotation_horizontal', self.ROTATION_RANGE,
                             f'{label} · {self.t("eye_horizontal")}'))
            parts[side + '_position'] = tuple(
                self._number(f'{side}_position_{a}', self.POSITION_RANGE, f'{label} · {a.upper()}')
                for a in ('x', 'y', 'z'))
        return EyeState(scale, **parts)

    def _write_state(self, state):
        self._writing = True
        try:
            for axis, value in zip('xyz', state.scale):
                self.variables[f'scale_{axis}'].set(f'{value:.6g}')
            for side in ('right', 'left'):
                rot = getattr(state, side + '_rotation')
                pos = getattr(state, side + '_position')
                for axis, value in zip(('vertical', 'horizontal'), rot):
                    self.variables[f'{side}_rotation_{axis}'].set(f'{value:.6g}')
                for axis, value in zip('xyz', pos):
                    self.variables[f'{side}_position_{axis}'].set(f'{value:.7f}')
        finally:
            self._writing = False
        self._refresh_diag(state)

    def _edit(self, change):
        try:
            state = change(self._read_state())
        except ValueError as error:
            self.diag_text.set(str(error))
            return
        self._write_state(state)
        self.history.record(state)

    def _link_changed(self):
        if self.link.get():
            self._edit(lambda s: s.mirror_from('right'))

    def _typed(self):
        """Typing in a field: keep the mirrored eye in step, then update the diagnosis."""
        if self._writing:
            return
        try:
            state = self._read_state()
        except ValueError as error:
            self.diag_text.set(str(error))
            return
        if self.link.get():
            linked = state.mirror_from('right')
            if linked != state:
                state = linked
                self._write_state(state)
        self.history.record(state)
        self._refresh_diag(state)

    def undo(self):
        self._write_state(self.history.undo())

    def redo(self):
        self._write_state(self.history.redo())

    def open_views(self):
        if getattr(self, 'views', None) is not None and self.views.alive:
            self.views.win.lift()
            return
        try:
            from .eye_views_ui import EyeViewsWindow
            self.views = EyeViewsWindow(self.win, self.t, self.path,
                                        EyeState.from_diff(self.original), self.history.current)
        except Exception as error:
            self.views = None
            messagebox.showerror(self.t('eye_editor'), self.t('eye_view_error', error=str(error)),
                                 parent=self.win)

    def _refresh_diag(self, state):
        views = getattr(self, 'views', None)
        if views is not None and views.alive:
            views.update(state)
        lines = []
        for code, d in eye_model.diagnose(state):
            if code == 'position_asymmetry':
                lines.append(self.t('eye_diag_pos', axis=d['axis'].upper(), value=f"{d['difference']:+.4f}"))
            elif code == 'rotation_asymmetry':
                lines.append(self.t('eye_diag_rot', axis=d['axis'].upper(), value=f"{d['difference']:+.2f}"))
            else:
                lines.append(self.t('eye_diag_range', field=d['field'], axis=d['axis'].upper(),
                                    value=f"{d['value']:.4g}", low=d['limits'][0], high=d['limits'][1]))
        self.diag_text.set('\n'.join(lines) if lines else self.t('eye_diag_ok'))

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
            diff = self._read_state().apply_to(FaceDiff(self.original.to_bytes()))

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
