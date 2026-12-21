"""Touch-up inside the 3D window: the sliders of the touch-up dialog, a retouch
brush painting straight on the model and an automatic fix, with undo.  Saving
goes through tools/touchup.py, so both windows write the same data."""
import json
import logging
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np

from . import commands, sculpt
from .editor import COLOUR_CONTROLS, SHAPE_CONTROLS, CONTROLS, History

LOG = logging.getLogger(__name__)
SKIN = 'face_bsm_alp'
HAIR = 'hair_parts_bsm'


def stroke_at(parts, textures, hit_point, part_index, triangle, radius):
    """Retouch dab (the format of tools/retouch.py) for a point on the model,
    or None where there is nothing to retouch."""
    part = parts[part_index]
    stem = part.texture
    if stem != SKIN and not stem.startswith(HAIR):
        return None
    face = part.faces[triangle]
    corners, uv = part.pos[face], part.uv[face]
    edges = (corners[1:] - corners[0]).T
    b, c = np.linalg.lstsq(edges, hit_point - corners[0], rcond=None)[0]
    u, v = np.array((1 - b - c, b, c)) @ uv
    height, width = textures[stem].shape[:2]
    texel = (uv[1:] - uv[0]) * (width, height)
    world = np.linalg.norm(np.cross(edges[:, 0], edges[:, 1]))
    if world <= 0:
        return None
    scale = np.sqrt(abs(texel[0, 0] * texel[1, 1] - texel[0, 1] * texel[1, 0]) / world)
    dab = dict(u=round(float(u % 1), 5), v=round(float(v % 1), 5),
               r=round(float(np.clip(radius * scale, 1.5, width / 10)), 2), strength=0.85)
    if stem == SKIN:
        dab['mode'] = 'erase'
    else:
        dab.update(mode='hair_erase', texture=stem)
    return dab


class TouchPanel(ttk.Frame):
    def __init__(self, parent, workspace):
        super().__init__(parent, padding=4)
        self.ws, self.t = workspace, workspace.t
        self.folder = None
        self.timer = None
        self.saving = None
        self.brush = tk.StringVar(self, 'off')
        self.auto = False
        self.no_hair = False
        self.vars = {key: tk.DoubleVar(self, 0) for key, _, _ in CONTROLS}
        self.history = History(self.state_now())
        self.saved = self.history.current
        self.strokes = ((), ())
        self.build()
        self.load()

    def build(self):
        # fixed height: the buttons below must not move when the text gets longer
        status = ttk.Frame(self, height=64, width=270)
        status.pack(fill='x')
        status.pack_propagate(False)
        self.note = ttk.Label(status, wraplength=270, justify='left', anchor='nw')
        self.note.pack(fill='both', expand=True)
        buttons = ttk.Frame(self)
        buttons.pack(fill='x', pady=2)
        self.save_button = ttk.Button(buttons, text=self.t('tp_save'), command=self.save, style='Accent.TButton')
        self.save_button.pack(side='left')
        ttk.Button(buttons, text=self.t('rt_undo'), command=self.undo).pack(side='left', padx=4)
        ttk.Button(buttons, text=self.t('ed_redo'), command=self.redo).pack(side='left')
        self.auto_button = ttk.Button(self, text=self.t('tp_auto'), command=self.auto_fix)
        self.auto_button.pack(fill='x', pady=2)
        ttk.Button(self, text=self.t('ed_restore'), command=self.restore_all).pack(fill='x')
        for value, key in (('off', 'tp_off'), ('skin', 'tp_erase')):
            ttk.Radiobutton(self, text=self.t(key), value=value, variable=self.brush,
                            command=self.brush_chosen).pack(anchor='w')

        ttk.Label(self, text=self.t('tp_cmd_title')).pack(anchor='w', pady=(4, 0))
        line = ttk.Frame(self)
        line.pack(fill='x')
        self.command = tk.StringVar(self)
        self.entry = ttk.Entry(line, textvariable=self.command)
        self.entry.pack(side='left', fill='x', expand=True)
        self.entry.bind('<Return>', lambda _: self.run_command())
        self.run_button = ttk.Button(line, text=self.t('tp_cmd_run'), command=self.run_command)
        self.run_button.pack(side='left', padx=(4, 0))
        ttk.Button(self, text=self.t('tp_help_button'), command=self.show_help).pack(fill='x', pady=2)

        area = ttk.Frame(self)
        area.pack(fill='both', expand=True, pady=(4, 0))
        canvas = tk.Canvas(area, highlightthickness=0, width=250,
                           background=ttk.Style(self).lookup('TFrame', 'background') or 'white')
        bar = ttk.Scrollbar(area, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        inner = ttk.Frame(canvas)
        window = canvas.create_window(0, 0, window=inner, anchor='nw')
        inner.bind('<Configure>', lambda _: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfigure(window, width=e.width))

        def wheel(event):
            canvas.yview_scroll(int(-event.delta / 120), 'units')
            return 'break'

        canvas.bind('<MouseWheel>', wheel)
        self.scales = []
        for title, controls in (('tp_colours', COLOUR_CONTROLS), ('shape_box', SHAPE_CONTROLS)):
            box = ttk.LabelFrame(inner, text=self.t(title), padding=4)
            box.pack(fill='x', pady=2)
            for key, low, high in controls:
                head = ttk.Frame(box)
                head.pack(fill='x')
                name = ttk.Label(head, text=self.t(key))
                name.pack(side='left')
                number = ttk.Label(head)
                number.pack(side='right')
                scale = ttk.Scale(box, from_=low, to=high, variable=self.vars[key],
                                  command=lambda _value: self.schedule())
                scale.pack(fill='x')
                scale.bind('<ButtonRelease-1>', lambda _: self.record(), add='+')
                scale.bind('<KeyRelease>', lambda _: self.record(), add='+')
                self.vars[key].trace_add('write', lambda *_, v=self.vars[key], n=number:
                                         n.configure(text=str(round(v.get()))))
                number.configure(text='0')
                self.scales.append(scale)
                for widget in (head, name, number, scale, box):
                    widget.bind('<MouseWheel>', wheel)

    # ------------------------------------------------------------ state
    def values(self):
        return {key: round(var.get()) for key, var in self.vars.items()}

    def state_now(self):
        return (tuple(self.values().values()), getattr(self, 'strokes', ((), ())), self.auto,
                getattr(self, 'no_hair', False))

    def modified(self):
        return self.folder is not None and self.state_now() != self.saved

    def load(self):
        """Read the stored adjustments of the face shown in the 3D window."""
        folder = self.ws.folder
        out, info = folder.parent, None
        if (out / '_original' / folder.name).is_dir():
            try:
                info = json.loads((out / (folder.name + '_info.json')).read_text(encoding='utf-8'))
            except (OSError, ValueError):
                LOG.info('no touch-up data for %s', folder)
        self.folder = folder if isinstance(info, dict) else None
        info = info if self.folder else {}
        adjust = info.get('adjust') or {}
        for key, var in self.vars.items():
            var.set(adjust.get(key, 0))
        self.strokes = (tuple(info.get('retouch') or ()), tuple(info.get('hair_retouch') or ()))
        self.auto = bool(info.get('auto_fix'))
        self.no_hair = bool(info.get('no_hair'))
        self.brush.set('off')
        self.history = History(self.state_now())
        self.saved = self.history.current
        self.note.configure(text=self.t('tp_hint' if self.folder else 'tp_unavailable'))
        for widget in (self.save_button, self.auto_button, self.run_button, *self.scales):
            widget.state(['!disabled' if self.folder else 'disabled'])

    def restore(self, state):
        values, self.strokes, self.auto, self.no_hair = state
        for var, value in zip(self.vars.values(), values):
            var.set(value)
        self.preview()

    def record(self):
        self.history.record(self.state_now())
        self.preview()

    def undo(self):
        if self.history.past:
            self.restore(self.history.undo())

    def redo(self):
        if self.history.future:
            self.restore(self.history.redo())

    def restore_all(self):
        if not self.folder:
            return
        for var in self.vars.values():
            var.set(0)
        self.strokes, self.auto, self.no_hair = ((), ()), False, False
        self.record()

    # ------------------------------------------------------------ preview
    def schedule(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
        self.timer = self.after(160, self.preview)

    def info_now(self):
        return dict(retouch=list(self.strokes[0]), hair_retouch=list(self.strokes[1]), auto_fix=self.auto,
                    no_hair=self.no_hair)

    def preview(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
        if not self.folder:
            return
        folder, values, info = self.folder, self.values(), self.info_now()

        if self.no_hair:
            values = dict(values, no_hair=True)

        def draft():
            from .model_viewer import Scene
            from tools.touchup import adjusted_head, preview_textures
            head = adjusted_head(str(folder.parent), folder.name, values)
            original = str(folder.parent / '_original' / folder.name)
            return Scene(folder, head=head, texture_overrides=preview_textures(original, values, info))

        if not self.ws.set_draft(draft, keep=True):
            self.note.configure(text=self.t('tp_sculpt_first'))
        elif self.modified():
            self.note.configure(text=self.t('tp_unsaved'))

    # ------------------------------------------------------------ automatic fix
    def auto_fix(self):
        """Look for faults that can be measured in the skin texture."""
        if not self.folder:
            return
        from pesfmt.ftex import Ftex
        from tools.touchup import speckle_mask
        source = self.folder.parent / '_original' / self.folder.name / (SKIN + '.ftex')
        patches = 0.0
        try:
            image = np.asarray(Ftex.read(source).image())
            count = int(speckle_mask(image).sum())
            try:
                from faceforge.hairmatch import reference_uvs
                from faceforge.skintone import even_skin_tone
                patches = even_skin_tone(image, reference_uvs(str(self.folder)))[1]['changed']
            except Exception:  # noqa: BLE001 (the head may not give reference points)
                LOG.info('skin tone check skipped', exc_info=True)
        except (OSError, ValueError) as error:
            messagebox.showerror(self.t('tp_auto'), str(error), parent=self.ws.win)
            return
        if count or patches >= 2.0:
            self.auto = True
            self.record()
        parts = []
        if count:
            parts.append(self.t('tp_auto_found', n=count))
        if patches >= 2.0:
            parts.append(self.t('tp_auto_tone'))
        self.note.configure(text=' '.join(parts) if parts else self.t('tp_auto_none'))

    # ------------------------------------------------------------ commands
    def run_command(self):
        if not self.folder:
            return
        name = commands.match(self.command.get(), self.t)
        if name is None:
            self.note.configure(text=self.t('tp_cmd_unknown'))
            return
        try:
            self.apply_command(name)
        except Exception as error:  # reading the face can fail in several ways
            LOG.exception('command %s failed', name)
            messagebox.showerror(self.t('tp_cmd_title'), str(error), parent=self.ws.win)
            return
        self.command.set('')
        self.note.configure(text=self.t('tp_cmd_done', name=self.t('tp_cmd_' + name).split('|')[0]))

    def apply_command(self, name):
        skin, hair = self.strokes
        if name in commands.STEPS:
            key, step = commands.STEPS[name]
            low, high = next((low, high) for k, low, high in CONTROLS if k == key)
            self.vars[key].set(max(low, min(high, round(self.vars[key].get()) + step)))
        elif name in ('hair_off', 'hair_on'):
            self.no_hair = name == 'hair_off'
        elif name in ('goatee', 'goatee_off'):
            skin = tuple(s for s in skin if not s.get('goatee'))
            if name == 'goatee':
                from .hairmatch import reference_uvs
                from pesfmt.ftex import Ftex
                source = self.folder.parent / '_original' / self.folder.name / (SKIN + '.ftex')
                size = Ftex.read(source).image().size[0]
                skin += tuple(commands.goatee(reference_uvs(str(self.folder)), size))
            self.strokes = (skin, hair)
        elif name == 'fix':
            return self.auto_fix()
        elif name == 'undo':
            return self.undo()
        else:
            return self.restore_all()
        self.record()

    def show_help(self):
        lines = [self.t('tp_help')]
        lines += ['• ' + self.t('tp_cmd_' + name).replace('|', ' / ') for name in commands.COMMANDS]
        win = tk.Toplevel(self)
        win.title(self.t('tp_help_button'))
        win.geometry('560x620')
        text = tk.Text(win, wrap='word', padx=12, pady=12, font='TkDefaultFont')
        text.insert('end', '\n'.join(lines))
        text.configure(state='disabled')
        text.pack(fill='both', expand=True)

    # ------------------------------------------------------------ brush
    def brush_chosen(self):
        if self.brush.get() != 'off':
            self.ws.sculpt_on.set(False)
        self.ws.draw_cursor()

    def painting(self):
        return bool(self.folder) and self.brush.get() != 'off'

    def paint(self, x, y):
        """One dab at a canvas position; True if something was painted."""
        ws = self.ws
        scene = ws.scene
        if scene is None or not ws.picture_box:
            return False
        left, top, side = ws.picture_box
        best = None
        for index, part in enumerate(scene.head.parts):
            hit = sculpt.pick(part.pos, part.faces, scene.center, scene.span, ws.camera, side, x - left, y - top)
            if hit is None:
                continue
            depth = (hit[0] @ ws.camera.rotation().T)[2]
            if best is None or depth > best[0]:
                best = (depth, index, hit)
        if best is None:
            return False
        _, index, (point, _normal, triangle) = best
        dab = stroke_at(scene.head.parts, scene.textures, point, index, triangle, ws.brush_radius() / 4)
        if dab is None:
            return False
        skin, hair = self.strokes
        if dab['mode'] == 'erase':
            skin += (dab,)
        else:
            hair += (dab,)
        self.strokes = (skin, hair)
        self.preview()
        return True

    # ------------------------------------------------------------ saving
    def save(self):
        if not self.folder or self.saving is not None or self.ws.sculpt_modified():
            return
        from tools.touchup import touch_up
        folder, values, info = self.folder, self.values(), self.info_now()
        auto, no_hair = info.pop('auto_fix'), info.pop('no_hair')
        state = self.state_now()
        self.save_button.state(['disabled'])
        self.note.configure(text=self.t('working'))
        self.saving = self.ws.pool.submit(touch_up, str(folder.parent), folder.name, retouch=info,
                                          auto_fix=auto, no_hair=no_hair,
                                          render_result=True, **values)

        def done():
            if not self.saving.done():
                self.after(100, done)
                return
            error, self.saving = self.saving.exception(), None
            self.save_button.state(['!disabled'])
            if error is None:
                self.saved = state
                self.note.configure(text=self.t('tp_saved'))
                self.ws.scene_factory = None
                self.ws.refresh()
            else:
                LOG.error('touch-up failed', exc_info=error)
                self.note.configure(text=self.t('ed_preview_error'))
                messagebox.showerror(self.t('tp_save'), str(error), parent=self.ws.win)

        self.after(100, done)
