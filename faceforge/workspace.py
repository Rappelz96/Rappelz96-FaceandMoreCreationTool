"""Tk workspace with coalesced asynchronous camera renders."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import logging
import time
import tkinter as tk
import numpy as np
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
from . import gpu_raster, local_cache
from .ui_style import shown, wrap_tail
from .model_viewer import Camera, Scene, VIEWS
from .view_schedule import ViewSchedule, TURN_SPEED, TURN_INTERVAL, WHEEL_HOLD
from .view_motion import GLIDE_SECONDS, between, face_camera
from .view_polish import Panel, Photo
from . import sculpt, hair_transform

LOG = logging.getLogger(__name__)
ADJUST_DEFAULTS = dict(dx=0.0, dy=0.0, dz=0.0, scale=100.0, turn_x=0.0, turn_y=0.0)


# 3D view quality (Settings > Performance): drawing size while turning, the sizes (times the screen size) a resting view is
# drawn again in the background, one after the other and scaled down, and the largest size in pixels
VIEW_PROFILES = {'fast': (256, (), 1024), 'balanced': (384, (1.25,), 1280), 'best': (384, (1.25, 2.0), 1600)}


def view_profile():
    from . import performance
    return VIEW_PROFILES[performance.current_options()['view_quality']]


def split_picture(before, after):
    """Left half of `before`, right half of `after`, with a line between them."""
    image = after.convert('RGB')
    half = image.size[0] // 2
    image.paste(before.convert('RGB').crop((0, 0, half, image.size[1])), (0, 0))
    image.paste((255, 196, 40), (half - 1, 0, half + 1, image.size[1]))
    return image


class Workspace:
    def __init__(self, parent, translate, folder, roots=(), embed=False):
        """embed: build into the frame `parent` (the main window's 3D page) instead of a window of its own."""
        self.t = translate
        self.embedded = embed
        if embed:
            self.win = ttk.Frame(parent)
            self.win.pack(fill='both', expand=True)
        else:
            self.win = tk.Toplevel(parent)
            self.win.title('Rappelz96 FaceandMore CreationTool · 3D')
            from .ui_style import apply_window_size
            apply_window_size(self.win, '1280x800', center=True)
            from .window_memory import remember
            remember(self.win, 'workspace_3d')
        self.camera = Camera()
        self.mode = 'textured'
        self.folder = Path(folder)
        self.marks = []                # (finding code, text) to ring in the picture
        self.scene = None
        self.scene_factory = None
        self.scene_revision = 0
        self.dragging = False
        self.sharp_stage = 0           # how many of the sharper pictures of the current view have been drawn
        self.sharp_next = False
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='FaceForge 3D')
        self.future = None
        self.capture = None
        self.mesh_index = None
        self.isolated = tk.BooleanVar(self.win, False)
        self.turntable = tk.BooleanVar(self.win, False)
        self.compare = tk.BooleanVar(self.win, False)   # show the saved face instead of the working state
        self.original = None
        self.light_dir = None
        self.dirty = True
        self.schedule = ViewSchedule()
        self.drawing = None            # (card, draft, size, started) of the picture being drawn
        self.wheel_until = 0.0         # the mouse wheel counts as interaction for a moment
        self.turned_at = None
        self.closed = False
        self.sculptor = None
        self.adjust = None                 # running hair/beard adjustment: base vertices per mesh, pivot, timer
        self.adjust_vars = {key: tk.DoubleVar(self.win, default) for key, default in ADJUST_DEFAULTS.items()}
        self.adjusting_reset = False
        self.stroke_from = None
        self.painting = False
        self.stale = False
        self.panel = None
        self.pointer = None
        self.picture_box = None
        self.rendered = None           # (picture, camera) last shown
        self.photo = Photo()
        self.split = False             # before | after in one picture
        self.side_drag = None          # set while the side photo dialog is open: move it with the mouse
        self.moving_side = False
        self.gliding = None            # (start, end, time) of a running camera flight
        self.large = tk.BooleanVar(self.win, False)
        self.sculpt_on = tk.BooleanVar(self.win, False)
        self.brush_size = tk.DoubleVar(self.win, 8)
        self.brush_strength = tk.DoubleVar(self.win, 50)
        self.brush_falloff = tk.DoubleVar(self.win, 50)
        self.symmetry = tk.BooleanVar(self.win, False)
        self.mask_mode = tk.BooleanVar(self.win, False)     # click protects an area, Shift+click frees it
        self.brushes = {self.t('sculpt_' + name): name for name in sculpt.BRUSHES}
        self.brush = tk.StringVar(self.win, self.t('sculpt_move'))
        self.last_dab = None
        toolbar = ttk.Frame(self.win, padding=6)
        toolbar.pack(fill='x')
        views = [self.t('3d_' + key) for key in ('front', 'back', 'left', 'right', 'top', 'bottom')] + ['¾ ←', '¾ →']
        view_box = ttk.Combobox(toolbar, values=views, state='readonly', width=18)
        view_box.current(0)
        view_box.pack(side='left')
        view_box.bind('<<ComboboxSelected>>', lambda _: self.view(view_box.current()))
        ttk.Button(toolbar, text=self.t('reset'), command=self.reset).pack(side='left', padx=4)
        self.modes = {self.t('3d_' + mode): mode for mode in ('textured', 'solid', 'wireframe', 'material')}
        box = self.mode_box = ttk.Combobox(toolbar, values=list(self.modes), state='readonly', width=22)
        saved = local_cache.load('view').get('mode')
        if saved in self.modes.values():
            self.mode = saved
        box.current(list(self.modes.values()).index(self.mode))
        box.pack(side='right')
        box.bind('<<ComboboxSelected>>', lambda _: self.change_mode(self.modes[box.get()]))
        actions = ttk.Frame(self.win, padding=(6, 0, 6, 4))
        actions.pack(fill='x')
        self.capture_button = ttk.Button(actions, text=self.t('3d_png'), command=self.save_png, state='disabled')
        self.capture_button.pack(side='left', padx=4)
        self.eye_button = ttk.Button(actions, text=self.t('eye_editor'), command=self.open_eye_editor)
        self.eye_button.pack(side='left', padx=4)
        self.update_eye_button()
        ttk.Checkbutton(actions, text=self.t('3d_turntable'), variable=self.turntable,
                        command=self.request).pack(side='left')
        ttk.Checkbutton(actions, text=self.t('3d_compare'), variable=self.compare,
                        command=self.toggle_compare).pack(side='left', padx=8)
        ttk.Checkbutton(actions, text=self.t('view_large') + ' (F)', variable=self.large,
                        command=self.apply_large).pack(side='left')
        self.beside = tk.BooleanVar(self.win, False)
        self.photo_pane = None                               # built when first switched on
        ttk.Checkbutton(actions, text=self.t('view_photo_beside'), variable=self.beside,
                        command=self.toggle_photo_pane).pack(side='left', padx=8)
        ttk.Button(actions, text=self.t('view_face') + ' (G)', command=self.zoom_face).pack(side='left', padx=8)
        # always visible, whichever tab is open: the list of typed commands and the mouse help
        helping = ttk.Frame(self.win)
        ttk.Button(helping, text='❓ ' + self.t('tp_help_button'), style='Accent.TButton',
                   command=lambda: self.panel.show_help()).pack(side='right', padx=4)
        wrap_tail(actions, helping)
        brush = ttk.Frame(self.win, padding=(6, 0, 6, 4))
        brush.pack(fill='x')
        explain = ttk.Label(self.win, text=self.t('ui_sub_brush'), style='Hint.TLabel', padding=(10, 0, 10, 4),
                            justify='left')
        explain.pack(fill='x')
        explain.bind('<Configure>', lambda e: e.widget.configure(wraplength=max(200, e.width - 20)))
        # in low windows the picture needs the room more than the explanation does
        self.win.bind('<Configure>', lambda e: e.widget is self.win and shown(explain, e.height >= 700, after=brush), add='+')
        ttk.Checkbutton(brush, text=self.t('sculpt_mode'), variable=self.sculpt_on,
                        command=self.toggle_sculpt).pack(side='left', padx=4)
        brush_box = ttk.Combobox(brush, textvariable=self.brush, values=list(self.brushes),
                                 state='readonly', width=12)
        brush_box.pack(side='left')
        brush_box.bind('<<ComboboxSelected>>', self.brush_changed)
        ttk.Checkbutton(brush, text='\u2744', variable=self.mask_mode, style='Toolbutton',
                        command=self.mask_changed).pack(side='left', padx=(6, 0))
        ttk.Button(brush, text='\u2744\u2715', width=4, command=self.clear_mask).pack(side='left')
        ttk.Checkbutton(brush, text=self.t('sculpt_symmetry'), variable=self.symmetry,
                        command=self.draw_cursor).pack(side='left', padx=(8, 0))
        for key, variable, low, high in (('sculpt_size', self.brush_size, 1, 40),
                                         ('sculpt_strength', self.brush_strength, 5, 100),
                                         ('sculpt_falloff', self.brush_falloff, 0, 100)):
            ttk.Label(brush, text=self.t(key)).pack(side='left', padx=(8, 2))
            ttk.Scale(brush, from_=low, to=high, variable=variable, length=70,
                      command=lambda _value: self.draw_cursor()).pack(side='left')
        edits = ttk.Frame(self.win)
        ttk.Button(edits, text=self.t('sculpt_save'), command=self.save_sculpt).pack(side='right')
        ttk.Button(edits, text=self.t('sculpt_redo'), command=self.redo).pack(side='right', padx=4)
        ttk.Button(edits, text=self.t('sculpt_undo'), command=self.undo).pack(side='right')
        wrap_tail(brush, edits)
        bottom = ttk.Frame(self.win)
        bottom.pack(side='bottom', fill='x')
        self.busy_bar = ttk.Progressbar(bottom, mode='determinate', maximum=1.0, length=180)     # shown while something loads
        self.status = ttk.Label(bottom, padding=5, style='Status.TLabel')
        self.status.pack(side='left', fill='x', expand=True)
        left = self.side_left = ttk.Frame(self.win, padding=8, style='Card.TFrame')
        left.pack(side='left', fill='y')
        ttk.Button(left, text=self.t('ab_faces'), command=self.choose).pack(fill='x')
        ttk.Button(left, text='FPK / FMDL …', command=self.choose_file).pack(fill='x', pady=4)
        ttk.Label(left, text=self.t('3d_meshes'), style='Panel.TLabel').pack(pady=5)
        self.meshes = self.make_list(left)
        self.meshes.bind('<<ListboxSelect>>', self.select_mesh)
        ttk.Checkbutton(left, text=self.t('3d_isolate'), variable=self.isolated,
                        command=self.request).pack(anchor='w', pady=4)
        ttk.Label(left, text='FPK / FMDL / FTEX', style='Panel.TLabel').pack(pady=5)
        self.parts = self.make_list(left)
        self.parts.bind('<<ListboxSelect>>', self.texture_preview)
        ttk.Label(left, text=self.t('3d_light'), style='Panel.TLabel').pack(pady=5)
        light = self.light_box = ttk.Combobox(left, state='readonly', values=[self.t('3d_' + key)
                                                            for key in ('front', 'left', 'right', 'top')])
        light.current(0)
        light.pack(fill='x')
        light.bind('<<ComboboxSelected>>', lambda _: self.change_light(light.current()))
        tabs = self.tabs = ttk.Notebook(self.win, width=300)
        tabs.pack(side='right', fill='y')
        right = ttk.Frame(tabs, padding=6)
        self.texture = ttk.Label(right, anchor='center')
        self.texture.pack(fill='x')
        self.selection_info = ttk.Label(right, wraplength=280, justify='left')
        self.selection_info.pack(fill='x', pady=4)
        ttk.Button(right, text=self.t('tex_btn'), command=self.open_texture_studio).pack(fill='x', pady=(0, 4))
        ttk.Button(right, text=self.t('lay_btn'), command=self.open_layer_studio).pack(fill='x', pady=(0, 4))
        ttk.Button(right, text=self.t('sc_btn'), command=self.open_skin_color).pack(fill='x', pady=(0, 4))
        ttk.Button(right, text=self.t('hs_btn'), command=self.open_hair_swap).pack(fill='x', pady=(0, 4))
        ttk.Button(right, text=self.t('sm_btn'), command=self.open_skin_match).pack(fill='x', pady=(0, 4))
        ttk.Button(right, text=self.t('sfp_btn'), command=self.open_skin_from_photo).pack(fill='x', pady=(0, 4))
        ttk.Button(right, text=self.t('cmp_btn'), command=self.open_photo_compare).pack(fill='x', pady=(0, 4))
        ttk.Button(right, text=self.t('mini_btn'), command=self.open_miniface_studio).pack(fill='x', pady=(0, 4))
        self.build_adjust(right)
        self.info = tk.Text(right, wrap='word', state='disabled', width=30)
        self.info.pack(fill='both', expand=True)
        from .touch_panel_tone import TouchPanel
        self.panel = TouchPanel(tabs, self)
        # three translated buttons do not fit in one row: save on top, undo/redo below
        save = self.panel.save_button
        undo, redo = save.master.winfo_children()[1:3]
        save.pack_forget()
        save.pack(fill='x', pady=(0, 2), before=undo)
        undo.pack_configure(fill='x', expand=True, padx=(0, 4))
        redo.pack_configure(fill='x', expand=True)
        tabs.add(self.panel, text=self.t('tp_tab'))
        tabs.add(right, text=self.t('tp_info'))
        self.hide_hair = False
        self.studio = None
        self.studio_tab = ttk.Frame(tabs)
        tabs.add(self.studio_tab, text=self.t('hst_title'))
        self.camera_panel = None
        self.camera_tab = ttk.Frame(tabs)
        tabs.add(self.camera_tab, text=self.t('cam_tab'))
        tabs.bind('<<NotebookTabChanged>>', self.open_studio, add='+')
        self.canvas = tk.Canvas(self.win, bg='#262a30', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Configure>', lambda _: self.request())
        from .viewport_overlay import ViewportOverlay
        self.overlay = ViewportOverlay(self.canvas, self.t, self.view, self.reset, self.zoom_by,
                                       self.toggle_wireframe, self.save_png)
        self.canvas.bind('<ButtonPress-1>', self.press)
        self.canvas.bind('<B1-Motion>', self.rotate)
        self.canvas.bind('<ButtonPress-3>', self.press)
        self.canvas.bind('<B3-Motion>', self.pan)
        self.canvas.bind('<ButtonRelease-1>', self.release)
        self.canvas.bind('<ButtonRelease-3>', self.release)
        self.canvas.bind('<ButtonPress-2>', self.press_middle)
        self.canvas.bind('<B2-Motion>', self.rotate_camera)
        self.canvas.bind('<ButtonRelease-2>', self.release)
        self.canvas.bind('<Motion>', self.hover)
        self.canvas.bind('<Leave>', self.leave)
        from .camera_panel import bind_keys
        bind_keys(self)
        for key, action in (('f', self.toggle_large), ('g', self.zoom_face)):
            for name in (key, key.upper()):
                self.canvas.bind(f'<{name}>', lambda _, run=action: run(), add='+')
        keys = self.win.winfo_toplevel() if embed else self.win
        for key, action in (('z', self.undo), ('y', self.redo)):
            for name in (key, key.upper()):
                keys.bind(f'<Control-{name}>', lambda _, run=action: self.win.winfo_ismapped() and run(), add='+')
        if not embed:
            self.win.protocol('WM_DELETE_WINDOW', self.ask_close)
        self.canvas.bind('<MouseWheel>', self.zoom)
        self.win.bind('<Destroy>', self.close, add='+')
        (self.win.winfo_toplevel() if embed else self.win).bind('<Escape>', self.escape, add='+')
        from .ui_style import fit_texts
        fit_texts(self.win)
        self.tick = self.win.after(30, self.poll)

    def open_studio(self, _event=None):
        """The Hair Studio and the camera tab are built when first opened (no library is read before)."""
        if self.tabs.select() == str(self.camera_tab):
            if self.camera_panel is None:
                self.camera_panel = Panel(self.camera_tab, self)
                self.camera_panel.pack(fill='both', expand=True)
            self.camera_panel.sync()
        if self.studio is None and self.tabs.select() == str(self.studio_tab):
            from .hair_categories import CategorizedHairStudio
            self.studio = CategorizedHairStudio(self.studio_tab, self)
            self.studio.pack(fill='both', expand=True)

    def build_adjust(self, parent):
        """Sliders that move, scale and turn the selected hair or beard group."""
        box = ttk.LabelFrame(parent, text=self.t('hair_adjust_title'), padding=6)
        box.pack(fill='x', pady=(0, 6))
        hint = ttk.Label(box, text=self.t('hair_adjust_hint'), style='Hint.TLabel', justify='left')
        hint.pack(fill='x')
        hint.bind('<Configure>', lambda e: e.widget.configure(wraplength=max(160, e.width - 8)))
        warn = ttk.Label(box, text=self.t('hair_adjust_warn'), style='Hint.TLabel', justify='left')
        warn.pack(fill='x', pady=(4, 0))
        warn.bind('<Configure>', lambda e: e.widget.configure(wraplength=max(160, e.width - 8)))
        self.adjust_sliders = []
        self.auto_button = ttk.Button(box, text=self.t('hair_auto_btn'), command=self.auto_fit)
        self.auto_button.pack(fill='x', pady=(6, 0))
        rows = (('hair_adjust_move', 'dx', -5, 5), ('', 'dy', -5, 5), ('', 'dz', -5, 5),
                ('hair_adjust_scale', 'scale', 95, 105), ('hair_adjust_tilt', 'turn_x', -5, 5),
                ('hair_adjust_turn', 'turn_y', -5, 5))
        for label, key, low, high in rows:
            if label:
                ttk.Label(box, text=self.t(label)).pack(anchor='w', pady=(4, 0))
            row = ttk.Frame(box)
            row.pack(fill='x')
            if key in ('dx', 'dy', 'dz'):
                ttk.Label(row, text=key[1].upper(), width=2).pack(side='left')
            slider = ttk.Scale(row, from_=low, to=high, variable=self.adjust_vars[key],
                               command=lambda _v: self.adjust_changed())
            slider.pack(side='left', fill='x', expand=True)
            slider.bind('<ButtonRelease-1>', lambda _e: self.adjust_commit())
            value = ttk.Label(row, width=5, anchor='e')
            value.pack(side='left')
            self.adjust_vars[key].trace_add('write', lambda *_a, v=value, k=key: v.configure(
                text=f'{self.adjust_vars[k].get():.0f}'))
            self.adjust_sliders.append(slider)
        self.gap_label = ttk.Label(box, style='Hint.TLabel', justify='left')
        self.gap_label.pack(fill='x', pady=(6, 0))
        self.gap_label.bind('<Configure>', lambda e: e.widget.configure(wraplength=max(160, e.width - 8)))
        self.update_adjust_state()

    def show_gap(self, measured, increase):
        """Tell how far the beard/hair got from the skin because of the adjustment."""
        if not measured:
            self.gap_label.configure(text=self.t('hair_adjust_nogap'))
        else:
            self.gap_label.configure(text=self.t('hair_adjust_gap').replace(
                '{mm}', f'{increase * 1000:.1f}').replace('{max}', f'{hair_transform.GAP_BUDGET * 1000:.0f}'))

    def adjust_kind(self):
        """'hair' or 'beard' when such a group is selected in the mesh list, else None."""
        if self.scene is None or self.compare.get():
            return None
        if getattr(self, 'forced_kind', None):
            return self.forced_kind
        if self.mesh_index is None:
            return None
        parts = len(self.scene.head.parts)
        if self.mesh_index < parts:
            return None
        group = self.scene.part(self.mesh_index)
        return group.name if group.name in ('hair', 'beard') else None

    def update_adjust_state(self):
        state = 'normal' if self.adjust_kind() else 'disabled'
        for slider in getattr(self, 'adjust_sliders', ()):
            slider.configure(state=state)
        if getattr(self, 'auto_button', None) is not None:      # the one click needs no selection: it takes every hair/beard group
            has = self.scene is not None and not self.compare.get() and any(
                g.name in ('hair', 'beard') for g in getattr(self.scene, 'groups', ()))
            self.auto_button.configure(state='normal' if has or state == 'normal' else 'disabled')

    def adjust_targets(self):
        """[(mesh, vertex index, weights, skin points, distances to the skin)] of every group of the selected
        kind, plus their common pivot.  Weights are 0 on the skin and grow with the distance from it."""
        kind = self.adjust_kind()
        if kind is None:
            return [], None
        targets, low, high = [], None, None
        for group in self.scene.groups:
            if group.name != kind:
                continue
            mesh = self.scene.head.face.model(group.model).meshes[group.source]
            index, weights = hair_transform.group_vertices(mesh.triangles, group.mask)
            if len(index):
                points = mesh.positions().astype(float)[index]
                low = points.min(0) if low is None else np.minimum(low, points.min(0))
                high = points.max(0) if high is None else np.maximum(high, points.max(0))
                skin = getattr(group, 'skin', None)
                gap = hair_transform.skin_gap(points, skin)
                if gap is not None:
                    weights = hair_transform.reach_weights(weights, gap)
                targets.append((mesh, index, weights, skin, gap))
        return targets, (None if low is None else (low + high) / 2)

    def auto_fit(self):
        """One click, always: with a hair or beard group selected that one is fitted, otherwise every hair and beard
        group of the face, one after the other."""
        kind = self.adjust_kind()
        kinds = [kind] if kind else [k for k in ('beard', 'hair') if any(
            g.name == k for g in getattr(self.scene, 'groups', ()))] if self.scene is not None else []
        if not kinds:
            self.gap_label.configure(text=self.t('hair_auto_none'))
            return
        texts = []
        for k in kinds:
            self.forced_kind = k
            try:
                self.auto_fit_one()
            finally:
                self.forced_kind = None
            texts.append(self.gap_label.cget('text'))
        if len(kinds) > 1:
            self.gap_label.configure(text=' / '.join(t for t in texts if t))

    def auto_fit_one(self):
        """Find the adjustment that brings the selected hair/beard closest to the head, put it on the
        sliders and commit it as one undo step (the usual limits and the gap budget still apply)."""
        if self.adjust is not None:
            self.adjust_commit()
        targets, pivot = self.adjust_targets()
        search = [(mesh.vertices, index, weights, skin) for mesh, index, weights, skin, _gap in targets]
        if not search or all(skin is None for *_rest, skin in search):
            self.gap_label.configure(text=self.t('hair_auto_none'))
            return
        self.win.configure(cursor='watch')
        self.win.update_idletasks()
        try:
            best, info = hair_transform.auto_adjust(search, pivot)
        finally:
            self.win.configure(cursor='')
        if best.identity or info['after'] >= info['before'] - 1e-5:
            self.gap_label.configure(text=self.t('hair_auto_fits'))
            return
        values = dict(dx=best.dx * 1000, dy=best.dy * 1000, dz=best.dz * 1000, scale=best.scale * 100,
                      turn_x=best.turn_x, turn_y=best.turn_y)
        for key, value in values.items():
            self.adjust_vars[key].set(value)
        self.adjust_changed()
        self.adjust_commit()
        self.gap_label.configure(text=self.t('hair_auto_done', a=f"{info['before'] * 1000:.1f}", b=f"{info['after'] * 1000:.1f}"))

    def adjust_values(self):
        v = {key: var.get() for key, var in self.adjust_vars.items()}
        return hair_transform.Adjust(dx=v['dx'] / 1000, dy=v['dy'] / 1000, dz=v['dz'] / 1000,
                                     scale=v['scale'] / 100, turn_x=v['turn_x'], turn_y=v['turn_y'])

    def adjust_changed(self):
        """Slider moved: show the result at once; one undo entry follows when the slider rests."""
        if self.adjusting_reset or self.stroke_from is not None:
            return
        if self.adjust is None:
            targets, pivot = self.adjust_targets()
            if not targets:
                return
            if self.sculptor is None or self.sculptor.scene is not self.scene:
                self.sculptor = sculpt.Sculptor(self.scene)
            self.adjust = dict(targets=targets, pivot=pivot, timer=None,
                               base=[{k: m.vertices[k].copy() for k in hair_transform.COLUMNS if k in m.vertices}
                                     for m, *_rest in targets])
        run = self.adjust
        if run['timer'] is not None:
            self.win.after_cancel(run['timer'])
        adjust = self.adjust_values()
        increase, measured = 0.0, False
        for (mesh, index, weights, skin, gap), base in zip(run['targets'], run['base']):
            _before, after, info = hair_transform.apply_limited(base, index, weights, adjust, run['pivot'], skin, gap)
            mesh.vertices.update(after)
            measured |= gap is not None
            increase = max(increase, info['increase'])
        self.show_gap(measured, increase)
        self.sculptor._publish()
        self.request()
        run['timer'] = self.win.after(600, self.adjust_commit)

    def adjust_commit(self):
        """Put the finished adjustment on the undo stack and set the sliders back to neutral."""
        run, self.adjust = self.adjust, None
        if run is None:
            return
        if run['timer'] is not None:
            try:
                self.win.after_cancel(run['timer'])
            except tk.TclError:
                pass
        entry = [(mesh, base, {k: mesh.vertices[k].copy() for k in base})
                 for (mesh, *_rest), base in zip(run['targets'], run['base'])
                 if not all(np.array_equal(base[k], mesh.vertices[k]) for k in base)]
        if entry:
            self.sculptor.undo_stack.append(entry)
            del self.sculptor.undo_stack[:-sculpt.UNDO_LIMIT]
            self.sculptor.redo_stack.clear()
            self.eye_allowed()
        self.gap_label.configure(text='')
        self.adjusting_reset = True
        try:
            for key, variable in self.adjust_vars.items():
                variable.set(ADJUST_DEFAULTS[key])
        finally:
            self.adjusting_reset = False

    @staticmethod
    def make_list(parent):
        frame = ttk.Frame(parent)
        frame.pack(fill='both', expand=True)
        style = ttk.Style(parent)
        listing = tk.Listbox(frame, width=24, height=6, exportselection=False,
                             background=style.lookup('TEntry', 'fieldbackground') or 'white',
                             foreground=style.lookup('TLabel', 'foreground') or 'black',
                             selectbackground=style.lookup('TButton', 'focuscolor') or '#155fa0',
                             selectforeground='white')
        vertical = ttk.Scrollbar(frame, orient='vertical', command=listing.yview)
        horizontal = ttk.Scrollbar(frame, orient='horizontal', command=listing.xview)
        listing.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        listing.grid(row=0, column=0, sticky='nsew')
        vertical.grid(row=0, column=1, sticky='ns')
        horizontal.grid(row=1, column=0, sticky='ew')
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return listing

    def choose(self):
        folder = filedialog.askdirectory(parent=self.win, initialdir=self.folder.parent)
        if folder:
            self.set_folder(folder)

    def choose_file(self):
        path = filedialog.askopenfilename(parent=self.win, initialdir=self.folder.parent,
                                         filetypes=[('PES FPK / FMDL', '*.fpk *.fmdl'), ('*', '*.*')])
        if path:
            self.set_folder(path)

    def set_folder(self, folder):
        folder = Path(folder)
        if folder == self.folder or not self.may_discard():
            return
        self.drop_sculptor()
        self.original = None
        self.compare.set(False)
        self.update_adjust_state()
        self.folder = folder
        self.update_eye_button()
        self.scene = None
        self.stale = False
        self.capture_button.configure(state='disabled')
        self.scene_factory = None
        self.scene_revision += 1
        self.panel.load()
        self.rendered = None
        self.canvas.delete('all')
        self.parts.delete(0, 'end')
        self.meshes.delete(0, 'end')
        self.mesh_index = None
        self.isolated.set(False)
        self.selection_info.configure(text='')
        self.texture.configure(image='')
        self.info.configure(state='normal')
        self.info.delete('1.0', 'end')
        self.info.configure(state='disabled')
        self.reset()

    def eye_fpk_path(self):
        if self.folder.is_dir():
            return self.folder / '#Win' / 'face.fpk'
        if self.folder.is_file() and self.folder.name.casefold() == 'face.fpk':
            return self.folder
        return None

    def update_eye_button(self):
        path = self.eye_fpk_path()
        enabled = bool(path and path.is_file())
        if hasattr(self, 'eye_button'):
            self.eye_button.state(['!disabled'] if enabled else ['disabled'])

    def open_eye_editor(self):
        path = self.eye_fpk_path()
        if path is None or not path.is_file():
            return
        try:
            from .eye_editor import EyeEditor
            EyeEditor(self.win, self.t, path, on_saved=self.refresh)
        except (OSError, KeyError, ValueError) as error:
            messagebox.showerror(self.t('eye_editor'), str(error), parent=self.win)

    def refresh(self):
        self.drop_sculptor()
        self.original = None
        self.scene = None
        self.scene_revision += 1
        self.request()

    def set_draft(self, factory, keep=False):
        """Show a preview built by factory.  keep leaves the old model in place
        for picking until the new one is ready (retouch brush)."""
        # Unsaved sculpting is never replaced by a slider preview.
        if self.sculpt_modified():
            return False
        self.drop_sculptor()
        self.sculpt_on.set(False)
        self.scene_revision += 1
        self.scene_factory = factory
        if keep:
            self.stale = True
        else:
            self.scene = None
        self.capture_button.configure(state='disabled')
        self.request()
        return True

    def view(self, i):
        self.overlay.set_active(i)
        yaw, pitch = VIEWS[i]
        self.glide(replace(self.camera, yaw=yaw, pitch=pitch))

    def reset(self):
        self.overlay.set_active(0)
        self.glide(Camera())

    def glide(self, target):
        """Fly to another camera; any own movement of the view ends the flight."""
        self.turntable.set(False)                    # a spinning head would end the flight at once
        self.gliding = (self.camera, target, time.monotonic())
        self.expected = self.camera
        self.glide_step()

    def glide_step(self):
        if self.gliding is None:
            return
        start, end, since = self.gliding
        if self.camera != self.expected:              # the user moved the view meanwhile
            self.gliding = None
            return
        share = (time.monotonic() - since) / GLIDE_SECONDS
        self.camera = self.expected = between(start, end, share)
        self.request()
        if share >= 1:
            self.gliding = None
        else:
            self.win.after(15, self.glide_step)

    def zoom_face(self):
        if self.scene is None or self.stroke_from is not None:
            return
        target = face_camera(self.scene, self.camera)
        if target is not None:
            self.turntable.set(False)
            self.glide(target)

    def toggle_large(self):
        self.large.set(not self.large.get())
        self.apply_large()

    def apply_large(self):
        """Hide or bring back the side columns so that the picture gets their room."""
        for column in (self.side_left, self.tabs):
            shown(column, not self.large.get(), before=self.canvas)
        self.canvas.focus_set()

    def toggle_compare(self):
        self.adjust_commit()
        self.update_adjust_state()
        if self.compare.get():
            self.turntable.set(False)
        self.status.configure(text=self.t('3d_compare_on') if self.compare.get() else str(self.folder))
        self.draw_cursor()
        self.request()

    def change_mode(self, mode):
        self.mode = mode
        local_cache.store('view', 'mode', mode)
        self.request()

    def zoom_by(self, factor):
        self.camera = replace(self.camera, zoom=max(.2, min(8, self.camera.zoom * factor)))
        self.request()

    def toggle_wireframe(self):
        mode = 'textured' if self.mode == 'wireframe' else 'wireframe'
        self.mode_box.set(next(label for label, key in self.modes.items() if key == mode))
        self.change_mode(mode)

    def change_light(self, index):
        self.light_dir = ((0.4, 0.6, 1), (-1, 0.3, 0.5), (1, 0.3, 0.5), (0, 1, 0.3))[index]
        self.request()

    # ------------------------------------------------------------ sculpting
    def sculpt_modified(self):
        self.adjust_commit()
        return self.sculptor is not None and self.sculptor.modified

    def may_discard(self):
        if self.sculpt_modified() and not messagebox.askyesno(
                self.t('sculpt_mode'), self.t('sculpt_discard'), parent=self.win):
            return False
        return not self.panel.modified() or messagebox.askyesno(
            self.t('tp_tab'), self.t('tp_discard'), parent=self.win)

    def drop_sculptor(self):
        self.sculptor = None
        self.stroke_from = None
        self.eye_allowed()

    def eye_allowed(self):
        # The eye editor writes into face.fpk and reloads; keep sculpting safe.
        if self.sculpt_modified():
            self.eye_button.state(['disabled'])
        else:
            self.update_eye_button()

    def toggle_sculpt(self):
        if self.sculpt_on.get():
            self.panel.brush.set('off')
        if self.sculpt_on.get() and self.scene_factory is not None:
            # A slider preview is not on disk: sculpt the saved face instead.
            self.scene_factory = None
            self.scene = None
            self.scene_revision += 1
            self.request()
        self.turntable.set(False)
        self.status.configure(text=self.t('sculpt_hint') if self.sculpt_on.get() else str(self.folder))
        self.draw_cursor()

    def brush_changed(self, _event=None):
        # MOVE is strong enough at half strength, the dab brushes need all of it.
        self.brush_strength.set(50 if self.brushes[self.brush.get()] == 'move' else 100)

    def brush_radius(self):
        return self.brush_size.get() / 100 * self.scene.span

    def pick(self, x, y):
        """Surface hit under a canvas position, or None."""
        if self.compare.get() or not ((self.sculpt_on.get() or self.panel.painting()) and self.scene is not None and self.picture_box):
            return None
        left, top, side = self.picture_box
        if self.isolated.get() and self.mesh_index is not None:
            part = self.scene.part(self.mesh_index)
            pos, faces = part.pos, part.faces
        else:
            pos, faces = self.scene.pos, self.scene.faces
        return sculpt.pick(pos, faces, self.scene.center, self.scene.span, self.camera,
                           side, x - left, y - top)

    def mark_points(self):
        """World places of the quality findings: both eyes, or the top of the hair.  Others have no single place."""
        from .eyeballs import lid_centres
        out = []
        for code, label in self.marks:
            if code.startswith('qc_eyes'):
                out += [(point, label) for point in lid_centres(self.scene.head).values()]
            elif 'hair' in code:
                hair = [p.pos for p in self.scene.head.parts if 'hair' in p.material.lower() and len(p.pos)]
                if hair:
                    points = np.concatenate(hair)
                    out.append((points[points[:, 1].argmax()], label))
        return out

    def draw_marks(self):
        self.canvas.delete('mark')
        if not self.marks or self.scene is None or not getattr(self, 'picture_box', None):
            return
        found = self.mark_points()
        if not found:
            return
        left, top, side = self.picture_box
        points = sculpt.to_screen(np.array([p for p, _ in found], np.float64), self.scene.center, self.scene.span,
                                  self.camera, side) + (left, top)
        for number, ((x, y), (_, label)) in enumerate(zip(points, found)):
            self.canvas.create_oval(x - 14, y - 14, x + 14, y + 14, outline='#ffb000', width=2, tags='mark')
            if number == 0 or label != found[number - 1][1]:
                self.canvas.create_text(x, y - 24, text=label, fill='#ffb000', tags='mark')

    def draw_cursor(self):
        self.canvas.delete('cursor')
        self.draw_marks()
        self.draw_mask()
        if self.pointer is None:
            return
        hit = self.pick(*self.pointer)
        if hit is None:
            return
        left, top, side = self.picture_box
        circle = sculpt.ring(hit[0], hit[1], self.brush_radius() / (4 if self.panel.painting() else 1))
        for mirrored in [circle, circle * sculpt.MIRROR][:2 if self.symmetry.get() else 1]:
            points = sculpt.to_screen(mirrored, self.scene.center, self.scene.span, self.camera,
                                      side) + (left, top)
            self.canvas.create_line(*points.ravel().tolist(), fill='#47f0da', width=2, tags='cursor')
        x, y = self.pointer
        self.canvas.create_oval(x-2, y-2, x+2, y+2, outline='#47f0da', tags='cursor')

    def hover(self, event):
        self.pointer = (event.x, event.y)
        if not self.dragging:
            self.draw_cursor()

    def leave(self, _event):
        if not self.dragging:
            self.pointer = None
            self.canvas.delete('cursor')

    def mask_changed(self):
        if self.mask_mode.get() and not self.sculpt_on.get():
            self.sculpt_on.set(True)
            self.toggle_sculpt()
        self.draw_cursor()

    def clear_mask(self):
        if self.sculptor is not None:
            self.sculptor.frozen = []
            self.draw_cursor()

    def draw_mask(self):
        if self.sculptor is None or self.sculptor.scene is not self.scene or not self.sculptor.frozen:
            return
        left, top, side = self.picture_box
        for centre, radius in self.sculptor.frozen:
            axis = self.camera_normal()
            points = sculpt.to_screen(sculpt.ring(centre, axis, radius), self.scene.center, self.scene.span,
                                      self.camera, side) + (left, top)
            self.canvas.create_line(*points.ravel().tolist(), fill='#4a8cff', width=2, dash=(4, 3), tags='cursor')

    def camera_normal(self):
        """Unit vector from the model towards the viewer (rings are drawn facing the camera)."""
        return self.camera.rotation().T @ np.array((0.0, 0.0, 1.0))

    def begin_stroke(self, event):
        hit = self.pick(event.x, event.y)
        if hit is None:
            return
        if self.sculptor is None or self.sculptor.scene is not self.scene:
            self.sculptor = sculpt.Sculptor(self.scene)
        if self.mask_mode.get():                                  # mask: protect / free an area, nothing is moved
            if event.state & 0x1:
                self.sculptor.unfreeze(hit[0], self.brush_radius(), self.symmetry.get())
            else:
                self.sculptor.freeze(hit[0], self.brush_radius(), self.symmetry.get())
            self.draw_cursor()
            return
        only = None
        if self.isolated.get() and self.mesh_index is not None:
            part = self.scene.part(self.mesh_index)
            if part.mesh < 0:             # a hair group is a view only
                self.status.configure(text=self.t('3d_group_note'))
                return
            only = (part.model, part.mesh)
        if self.sculptor.begin(hit[0], self.brush_radius(), self.brush_strength.get() / 100,
                               self.brush_falloff.get() / 100, only, self.brushes[self.brush.get()],
                               self.symmetry.get()):
            self.stroke_from = (event.x, event.y)
            self.last_dab = hit[0]
            self.request()

    def drag_stroke(self, event):
        self.pointer = (event.x, event.y)
        if self.sculptor.stroke['brush'] == 'move':
            x, y = self.stroke_from
            vector = sculpt.drag_vector(event.x - x, event.y - y, self.scene.span, self.camera,
                                        self.picture_box[2])
            applied = self.sculptor.drag(vector)
        else:
            hit = self.pick(event.x, event.y)
            if hit is None or ((hit[0] - self.last_dab) ** 2).sum() < (self.brush_radius() / 4) ** 2:
                self.draw_cursor()
                return
            self.last_dab = hit[0]
            applied = self.sculptor.dab(hit[0])
        if applied < 1:
            self.status.configure(text=self.t('sculpt_limited'))
        self.request()

    def escape(self, _event=None):
        if self.stroke_from is not None:
            self.sculptor.cancel()
            self.stroke_from = None
            self.dragging = False
            self.request()
        elif not self.embedded:
            self.ask_close()

    def ask_close(self):
        if self.may_discard():
            self.win.destroy()

    def undo(self):
        self.history('undo')

    def redo(self):
        self.history('redo')

    def history(self, step):
        self.adjust_commit()
        if self.sculptor is None or self.stroke_from is not None:
            return
        if getattr(self.sculptor, step)():
            self.eye_allowed()
            self.request()

    def save_sculpt(self):
        if not self.sculpt_modified() or self.stroke_from is not None:
            return
        source = self.sculptor.scene.folder
        if source.is_dir():
            path = filedialog.askdirectory(parent=self.win, title=self.t('sculpt_save'),
                                           initialdir=source.parent)
        else:
            path = filedialog.asksaveasfilename(parent=self.win, title=self.t('sculpt_save'),
                                                defaultextension=source.suffix, initialdir=source.parent)
        if not path:
            return
        try:
            target = self.sculptor.save_copy(path)
        except FileExistsError:
            messagebox.showerror(self.t('sculpt_save'), self.t('sculpt_exists'), parent=self.win)
        except (OSError, ValueError) as error:
            LOG.exception('saving the sculpted copy failed')
            messagebox.showerror(self.t('sculpt_save'), str(error), parent=self.win)
        else:
            self.eye_allowed()
            messagebox.showinfo(self.t('sculpt_save'), self.t('sculpt_saved') + '\n' + str(target),
                                parent=self.win)

    # ------------------------------------------------------------ camera
    def press(self, event):
        if self.stroke_from is not None:
            return
        self.turntable.set(False)
        self.dragging = True
        self.last = (event.x, event.y)
        if event.num == 1 and self.side_drag and self.photo.side_matches(self.folder, self.camera):
            self.moving_side = True
        elif event.num == 1 and self.panel.painting():
            self.painting = self.panel.paint(event.x, event.y)
            self.last_paint = (event.x, event.y)
        elif event.num == 1 and self.sculpt_on.get():
            self.begin_stroke(event)

    def press_middle(self, event):
        self.press(event)

    def release(self, event):
        if self.stroke_from is not None:
            if event.num != 1:
                return
            self.stroke_from = None
            self.sculptor.end()
            self.eye_allowed()
        if self.painting and event.num == 1:
            self.painting = False
            self.panel.record()
        self.dragging = False
        self.moving_side = False
        self.request()

    def rotate(self, event):
        if self.moving_side and self.side_drag:
            x, y = self.last
            size = (self.picture_box[2] if self.picture_box else 1) * self.camera.zoom
            self.last = (event.x, event.y)
            self.side_drag((event.x - x) / size * 100, (event.y - y) / size * 100)
        elif self.painting:
            self.pointer = (event.x, event.y)
            x, y = self.last_paint
            if (event.x - x) ** 2 + (event.y - y) ** 2 >= 64:
                self.last_paint = (event.x, event.y)
                self.panel.paint(event.x, event.y)
        elif self.stroke_from is not None:
            self.drag_stroke(event)
        else:
            self.rotate_camera(event)

    def rotate_camera(self, event):
        if self.overlay.active is not None:
            self.overlay.set_active(None)
        if self.stroke_from is not None:
            return
        x, y = self.last
        self.camera = replace(self.camera, yaw=(self.camera.yaw + (event.x-x)*0.7) % 360,
                              pitch=max(-90, min(90, self.camera.pitch + (event.y-y)*0.7)))
        self.last = (event.x, event.y)
        self.request()

    def pan(self, event):
        if self.stroke_from is not None:
            return
        x, y = self.last
        size = max(1, min(self.canvas.winfo_width(), self.canvas.winfo_height()))
        self.camera = replace(self.camera, pan_x=self.camera.pan_x+(event.x-x)/size/self.camera.zoom,
                              pan_y=self.camera.pan_y+(event.y-y)/size/self.camera.zoom)
        self.last = (event.x, event.y)
        self.request()

    def zoom(self, event):
        if self.stroke_from is not None:
            return 'break'
        self.camera = replace(self.camera, zoom=max(.2, min(8, self.camera.zoom * 1.15 ** (event.delta/120))))
        self.wheel_until = time.monotonic() + WHEEL_HOLD
        self.request()
        return 'break'

    def request(self):
        self.dirty = True
        self.sharp_stage = 0
        panel = getattr(self, 'camera_panel', None)
        if panel is not None and panel.winfo_ismapped():
            panel.sync()

    @staticmethod
    def render(folder, scene, camera, size, mode, factory, part_index=None, light_dir=None,
               compare=False, original=None, draft=False, split=False):
        """compare: draw the face as saved on disk (same camera) instead of the working state.
        split: the saved face in the left half, the working state in the right half."""
        if scene is None:
            scene = factory() if factory else Scene(folder)
            if not factory:          # a saved face: also split its hair model into scalp / hair / beard
                try:
                    scene.load_groups()
                except Exception:
                    LOG.exception('hair groups of %s', folder)
        quick = {'draft': True} if draft else {}
        if compare:
            original = original or Scene(folder)
            return folder, scene, original.render(camera, size, mode, part_index, light_dir, **quick), original
        image = scene.render(camera, size, mode, part_index, light_dir, **quick)
        if split:
            original = original or Scene(folder)
            before = original.render(camera, size, mode, part_index, light_dir, **quick)
            image = split_picture(before, image)
        return folder, scene, image, original

    @staticmethod
    def capture_png(scene, camera, mode, part_index, path, light_dir=None):
        image = scene.render(camera, 1024, mode, part_index, light_dir)
        # Exclusive output creation protects existing exports and source files.
        with path.open('xb') as output:
            try:
                image.save(output, format='PNG')
            except Exception:
                output.close()
                path.unlink(missing_ok=True)
                raise
        return path

    def save_png(self):
        if self.scene is None or self.capture is not None:
            return
        scene, camera, mode, light = self.scene, self.camera, self.mode, self.light_dir
        index = self.mesh_index if self.isolated.get() else None
        path = filedialog.asksaveasfilename(parent=self.win, defaultextension='.png',
                                            filetypes=[('PNG', '*.png')])
        if path and not self.closed:
            self.capture_button.configure(state='disabled')
            self.capture = self.pool.submit(self.capture_png, scene, camera, mode, index, Path(path), light)

    def select_mesh(self, _event=None):
        if not self.scene or not self.meshes.curselection():
            return
        self.adjust_commit()
        self.mesh_index = self.meshes.curselection()[0]
        part = self.scene.part(self.mesh_index)
        name = self.t('3d_group_' + part.name) if part.mesh < 0 else part.name
        self.selection_info.configure(text=f'UV0 · {name}\n{part.material}\nV: {len(part.pos):,}  △: {len(part.faces):,}')
        self.show_texture(self.scene.uv_preview(self.mesh_index))
        self.update_adjust_state()
        if self.adjust_kind():
            self.tabs.select(self.tabs.tabs()[-1])
        self.request()

    def poll(self):
        if self.capture and self.capture.done():
            try:
                path = self.capture.result()
                messagebox.showinfo('PNG', str(path), parent=self.win)
            except Exception as error:
                messagebox.showerror('PNG', str(error), parent=self.win)
            self.capture = None
            if self.scene is not None:
                self.capture_button.configure(state='normal')
        if self.future and self.future.done():
            if self.drawing and self.scene is not None:            # the first picture includes loading
                card, draft, size, started = self.drawing
                self.schedule.measured(card, draft, size, time.monotonic() - started)
            self.drawing = None
            try:
                folder, scene, image, original = self.future.result()
                if original is not None and self.requested_revision == self.scene_revision:
                    self.original = original
                if folder == self.folder and self.requested_revision == self.scene_revision:
                    if self.scene is not scene:
                        self.stale = False
                        self.scene = scene
                        if self.capture is None:
                            self.capture_button.configure(state='normal')
                        self.mesh_index = None
                        self.isolated.set(False)
                        self.meshes.delete(0, 'end')
                        self.update_adjust_state()
                        self.selection_info.configure(text='')
                        self.texture.configure(image='')
                        for part in scene.head.parts:
                            self.meshes.insert('end', f'{part.model} / {part.name} [{part.mesh}]')
                        for group in getattr(scene, 'groups', ()):
                            self.meshes.insert('end', '• ' + self.t('3d_group_' + group.name))
                        self.parts.delete(0, 'end')
                        for stem in scene.textures:
                            self.parts.insert('end', stem)
                        self.info.configure(state='normal')
                        self.info.delete('1.0', 'end')
                        self.info.insert('end', scene.report())
                        self.info.configure(state='disabled')
                    display_size = max(1, min(self.canvas.winfo_width(), self.canvas.winfo_height()))
                    image = image.resize((display_size, display_size), Image.Resampling.LANCZOS if image.size[0] > display_size
                                         else Image.Resampling.BICUBIC)
                    self.rendered = (image, self.camera)
                    self.present()
                    self.status.configure(text=self.t('3d_compare_on') if self.compare.get() else
                                          self.t('sculpt_hint') if self.sculpt_on.get() else str(folder))
            except Exception as error:
                LOG.exception('3D workspace render failed for %s', self.folder)
                if self.requested_folder == self.folder and self.requested_revision == self.scene_revision:
                    self.scene = None
                    self.capture_button.configure(state='disabled')
                    self.status.configure(text=f"{self.t('ed_preview_error')} {error}")
            self.future = None
        now = time.monotonic()
        if self.wheel_until and now >= self.wheel_until:
            self.wheel_until = 0.0
            self.request()                                     # the wheel rests: full quality again
        interacting = self.dragging or bool(self.wheel_until)
        visible = bool(self.canvas.winfo_viewable())
        turning = self.turntable.get() and self.scene is not None and visible
        if turning and self.future is None and (self.turned_at is None or now - self.turned_at >= TURN_INTERVAL):
            step = TURN_SPEED * min(0.25, now - self.turned_at if self.turned_at else TURN_INTERVAL)
            self.camera = replace(self.camera, yaw=(self.camera.yaw + step) % 360)
            self.turned_at = now
            self.request()
        elif not turning:
            self.turned_at = None
        card = self.mode in ('textured', 'material') and gpu_raster.available()
        shown = max(128, min(self.canvas.winfo_width(), self.canvas.winfo_height()))
        drag_size, stages, size_cap = view_profile()
        if not self.dirty and self.future is None and not interacting and not turning and self.scene is not None \
                and self.sharp_stage < len(stages) \
                and self.schedule.allows_sharp(card, min(int(shown * stages[self.sharp_stage]), size_cap)):
            self.dirty = self.sharp_next = True                # nothing changed: draw the view again, sharper
        if self.dirty and self.future is None and visible:     # a hidden view is drawn when it is shown again
            self.dirty = False
            draft = interacting or turning
            if draft:
                from . import performance
                quality = performance.current_options()['view_quality']
                size = self.schedule.drag_size(shown, card, quality, drag_size)
            else:
                size = max(128, min(512, shown))
            if self.sharp_next:                  # larger than the screen, scaled down: smooth edges and fine texture
                size = min(int(shown * stages[min(self.sharp_stage, len(stages) - 1)]), size_cap)
                self.sharp_stage += 1
                self.sharp_next = False
                draft = False
            self.status.configure(text=self.t('working'))
            self.requested_folder = self.folder
            self.requested_revision = self.scene_revision
            index = self.mesh_index if self.scene and self.isolated.get() else None
            self.drawing = (card, draft, size, now)
            if self.scene is not None:
                self.scene.hide_hair = self.hide_hair
            self.future = self.pool.submit(self.render, self.folder, None if self.stale else self.scene, self.camera, size, self.mode, self.scene_factory, index, self.light_dir,
                                    self.compare.get(), self.original, draft, self.split)
        wait = 5 if self.future is not None or interacting else 15 if turning else 30 if visible else 200
        self.tick = self.win.after(wait, self.poll)

    def present(self):
        """Put the last finished picture (and the photo, when switched on) on the canvas; nothing is rendered."""
        if self.rendered is None:
            return
        image, camera = self.rendered
        display_size = image.size[0]
        image = self.photo.compose(image, self.folder, camera, settled=not self.dragging)
        self.picture = ImageTk.PhotoImage(image, master=self.canvas)
        self.canvas.delete('all')
        self.canvas.create_image(self.canvas.winfo_width()/2, self.canvas.winfo_height()/2, image=self.picture)
        self.picture_box = (self.canvas.winfo_width()/2 - display_size/2,
                            self.canvas.winfo_height()/2 - display_size/2, display_size)
        self.photo.draw_corner(self.canvas, self.folder, display_size)
        if self.photo_pane is not None:
            self.photo_pane.show(self.folder)
        self.draw_cursor()
        if self.camera_panel is not None:
            self.camera_panel.photo_problem(self.photo.problem)

    def set_light(self, direction):
        """Light from any direction; it shows in the material view, so that view is switched on."""
        self.light_dir = direction
        self.light_box.set(self.t('light_custom'))
        if self.mode != 'material':
            self.mode_box.set(next(label for label, key in self.modes.items() if key == 'material'))
            self.change_mode('material')
        else:
            self.request()

    def open_texture_studio(self):
        if getattr(self, 'texture_window', None) is not None and self.texture_window.win.winfo_exists():
            self.texture_window.win.lift()
            return
        from .texture_studio_ui import TextureStudio
        self.texture_window = TextureStudio(self.win, self.t, self.folder, self.folder.parent / '_original' / self.folder.name)

    def open_layer_studio(self):
        if getattr(self, 'layer_studio', None) is not None and self.layer_studio.win.winfo_exists():
            self.layer_studio.win.lift()
            return
        from .texture_layers_ui import LayerStudio
        self.layer_studio = LayerStudio(self.win, self.t, self.folder, on_preview=self.preview_texture)

    def preview_texture(self, stem, image):
        """Live 3D preview of an edited texture (PIL RGBA, full size); None goes back to the saved face."""
        if image is None:
            self.scene_factory = None
            self.refresh()
            return
        import numpy as np
        folder, array = self.folder, np.asarray(image.convert('RGBA'), np.float32)
        self.set_draft(lambda: Scene(folder, texture_overrides={stem: array}))

    def open_skin_color(self):
        if getattr(self, 'skin_color', None) is not None and self.skin_color.win.winfo_exists():
            self.skin_color.win.lift()
            return
        from .skin_color_ui import SkinColorDialog
        self.skin_color = SkinColorDialog(self.win, self.t, self.folder)

    def open_skin_from_photo(self):
        from . import skin_from_photo_ui
        skin_from_photo_ui.run(self.win, self.t, self.folder, self.status,
                               on_done=lambda folder: Workspace(self.win, self.t, folder))

    def open_skin_match(self):
        if getattr(self, 'skin_match', None) is not None and self.skin_match.win.winfo_exists():
            self.skin_match.win.lift()
            return
        from .skin_match_ui import SkinMatchWindow
        self.skin_match = SkinMatchWindow(self.win, self.t, self.folder)

    def open_hair_swap(self):
        if getattr(self, 'hair_swap', None) is not None and self.hair_swap.win.winfo_exists():
            self.hair_swap.win.lift()
            return
        from .hair_swap_ui import HairSwapWindow
        self.hair_swap = HairSwapWindow(self.win, self.t, self.folder, report=self.show_progress)

    def show_progress(self, text='', fraction=False):
        """Loading progress on the 3D page: a text and a bar in the status line (fraction None = busy, False = done)."""
        if fraction is False:
            self.busy_bar.stop()
            self.busy_bar.pack_forget()
            self.status.configure(text=self.t('3d_compare_on') if self.compare.get() else str(self.folder))
            return
        if not self.busy_bar.winfo_ismapped():
            self.busy_bar.pack(side='right', padx=8, pady=4)
        if fraction is None:
            self.busy_bar.configure(mode='indeterminate')
            self.busy_bar.start(14)
        else:
            self.busy_bar.stop()
            self.busy_bar.configure(mode='determinate', value=fraction)
        self.status.configure(text=text)

    def toggle_photo_pane(self):
        if self.photo_pane is None:
            from .photo_pane import PhotoPane
            self.photo_pane = PhotoPane(self.canvas, self.photo, self.t('cam_nophoto'))
        self.photo_pane.toggle(self.beside.get())
        self.photo_pane.show(self.folder)

    def open_photo_compare(self):
        if getattr(self, 'photo_compare', None) is not None and self.photo_compare.win.winfo_exists():
            self.photo_compare.win.lift()
            return
        from .photo_compare_ui import PhotoCompareWindow
        self.photo_compare = PhotoCompareWindow(self.win, self.t, self.folder)

    def open_miniface_studio(self):
        if getattr(self, 'mini_studio', None) is not None and self.mini_studio.win.winfo_exists():
            self.mini_studio.win.lift()
            return
        from .miniface_studio_ui import MinifaceStudio
        self.mini_studio = MinifaceStudio(self.win, self.t, self.folder.parent, self.folder.name)

    def texture_preview(self, _event):
        if self.scene and self.parts.curselection():
            stem = self.parts.get(self.parts.curselection()[0])
            image = Image.fromarray(self.scene.textures[stem].astype('uint8'), 'RGBA')
            image.thumbnail((240, 240))
            self.selection_info.configure(text=stem + '.ftex')
            self.show_texture(image)

    def show_texture(self, image):
        self.texture.picture = ImageTk.PhotoImage(image, master=self.texture)
        self.texture.configure(image=self.texture.picture)

    def close(self, event):
        if event.widget is self.win and not self.closed:
            self.closed = True
            self.win.after_cancel(self.tick)
            self.pool.shutdown(wait=False, cancel_futures=True)
