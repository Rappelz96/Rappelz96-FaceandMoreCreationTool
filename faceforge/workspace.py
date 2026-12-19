"""Tk workspace with coalesced asynchronous camera renders."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import logging
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
from .model_viewer import Camera, Scene, VIEWS

LOG = logging.getLogger(__name__)


class Workspace:
    def __init__(self, parent, translate, folder, roots=()):
        self.t = translate
        self.win = tk.Toplevel(parent)
        self.win.title('FaceForge · 3D')
        from .ui_style import apply_window_size
        apply_window_size(self.win, '1280x800', center=True)
        self.camera = Camera()
        self.mode = 'textured'
        self.folder = Path(folder)
        self.scene = None
        self.scene_factory = None
        self.scene_revision = 0
        self.dragging = False
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='FaceForge 3D')
        self.future = None
        self.capture = None
        self.mesh_index = None
        self.isolated = tk.BooleanVar(self.win, False)
        self.turntable = tk.BooleanVar(self.win, False)
        self.light_dir = None
        self.dirty = True
        self.closed = False
        toolbar = ttk.Frame(self.win, padding=6)
        toolbar.pack(fill='x')
        views = [self.t('3d_' + key) for key in ('front', 'back', 'left', 'right', 'top', 'bottom')] + ['¾ ←', '¾ →']
        view_box = ttk.Combobox(toolbar, values=views, state='readonly', width=18)
        view_box.current(0)
        view_box.pack(side='left')
        view_box.bind('<<ComboboxSelected>>', lambda _: self.view(view_box.current()))
        ttk.Button(toolbar, text=self.t('reset'), command=self.reset).pack(side='left', padx=4)
        self.modes = {self.t('3d_' + mode): mode for mode in ('textured', 'solid', 'wireframe', 'material')}
        box = ttk.Combobox(toolbar, values=list(self.modes), state='readonly', width=22)
        box.current(0)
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
        self.status = ttk.Label(self.win, padding=5, style='Status.TLabel')
        self.status.pack(side='bottom', fill='x')
        left = ttk.Frame(self.win, padding=8, style='Card.TFrame')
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
        light = ttk.Combobox(left, state='readonly', values=[self.t('3d_' + key)
                                                            for key in ('front', 'left', 'right', 'top')])
        light.current(0)
        light.pack(fill='x')
        light.bind('<<ComboboxSelected>>', lambda _: self.change_light(light.current()))
        right = ttk.Frame(self.win, padding=6, width=300)
        right.pack(side='right', fill='y')
        right.pack_propagate(False)
        self.texture = ttk.Label(right, anchor='center')
        self.texture.pack(fill='x')
        self.selection_info = ttk.Label(right, wraplength=280, justify='left')
        self.selection_info.pack(fill='x', pady=4)
        self.info = tk.Text(right, wrap='word', state='disabled', width=30)
        self.info.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(self.win, bg='#262a30', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Configure>', lambda _: self.request())
        self.canvas.bind('<ButtonPress-1>', self.press)
        self.canvas.bind('<B1-Motion>', self.rotate)
        self.canvas.bind('<ButtonPress-3>', self.press)
        self.canvas.bind('<B3-Motion>', self.pan)
        self.canvas.bind('<ButtonRelease-1>', self.release)
        self.canvas.bind('<ButtonRelease-3>', self.release)
        self.canvas.bind('<MouseWheel>', self.zoom)
        self.win.bind('<Destroy>', self.close, add='+')
        self.win.bind('<Escape>', lambda _: self.win.destroy())
        self.tick = self.win.after(30, self.poll)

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
        if folder == self.folder:
            return
        self.folder = folder
        self.update_eye_button()
        self.scene = None
        self.capture_button.configure(state='disabled')
        self.scene_factory = None
        self.scene_revision += 1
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
        self.scene = None
        self.scene_revision += 1
        self.request()

    def set_draft(self, factory):
        self.scene_revision += 1
        self.scene_factory = factory
        self.scene = None
        self.capture_button.configure(state='disabled')
        self.request()

    def view(self, i):
        yaw, pitch = VIEWS[i]
        self.camera = replace(self.camera, yaw=yaw, pitch=pitch)
        self.request()

    def reset(self):
        self.camera = Camera()
        self.request()

    def change_mode(self, mode):
        self.mode = mode
        self.request()

    def change_light(self, index):
        self.light_dir = ((0.4, 0.6, 1), (-1, 0.3, 0.5), (1, 0.3, 0.5), (0, 1, 0.3))[index]
        self.request()

    def press(self, event):
        self.turntable.set(False)
        self.dragging = True
        self.last = (event.x, event.y)

    def release(self, _event):
        self.dragging = False
        self.request()

    def rotate(self, event):
        x, y = self.last
        self.camera = replace(self.camera, yaw=(self.camera.yaw + (event.x-x)*0.7) % 360,
                              pitch=max(-90, min(90, self.camera.pitch + (event.y-y)*0.7)))
        self.press(event)
        self.request()

    def pan(self, event):
        x, y = self.last
        size = max(1, min(self.canvas.winfo_width(), self.canvas.winfo_height()))
        self.camera = replace(self.camera, pan_x=self.camera.pan_x+(event.x-x)/size/self.camera.zoom,
                              pan_y=self.camera.pan_y+(event.y-y)/size/self.camera.zoom)
        self.press(event)
        self.request()

    def zoom(self, event):
        self.camera = replace(self.camera, zoom=max(.2, min(8, self.camera.zoom * 1.15 ** (event.delta/120))))
        self.request()
        return 'break'

    def request(self):
        self.dirty = True

    @staticmethod
    def render(folder, scene, camera, size, mode, factory, part_index=None, light_dir=None):
        if scene is None:
            scene = factory() if factory else Scene(folder)
        return folder, scene, scene.render(camera, size, mode, part_index, light_dir)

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
        self.mesh_index = self.meshes.curselection()[0]
        part = self.scene.head.parts[self.mesh_index]
        self.selection_info.configure(text=f'UV0 · {part.name}\n{part.material}\nV: {len(part.pos):,}  △: {len(part.faces):,}')
        self.show_texture(self.scene.uv_preview(self.mesh_index))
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
            try:
                folder, scene, image = self.future.result()
                if folder == self.folder and self.requested_revision == self.scene_revision:
                    if self.scene is not scene:
                        self.scene = scene
                        if self.capture is None:
                            self.capture_button.configure(state='normal')
                        self.mesh_index = None
                        self.isolated.set(False)
                        self.meshes.delete(0, 'end')
                        self.selection_info.configure(text='')
                        self.texture.configure(image='')
                        for part in scene.head.parts:
                            self.meshes.insert('end', f'{part.model} / {part.name} [{part.mesh}]')
                        self.parts.delete(0, 'end')
                        for stem in scene.textures:
                            self.parts.insert('end', stem)
                        self.info.configure(state='normal')
                        self.info.delete('1.0', 'end')
                        self.info.insert('end', scene.report())
                        self.info.configure(state='disabled')
                    display_size = max(1, min(self.canvas.winfo_width(), self.canvas.winfo_height()))
                    image = image.resize((display_size, display_size), Image.Resampling.BILINEAR)
                    self.picture = ImageTk.PhotoImage(image, master=self.canvas)
                    self.canvas.delete('all')
                    self.canvas.create_image(self.canvas.winfo_width()/2, self.canvas.winfo_height()/2, image=self.picture)
                    self.status.configure(text=str(folder))
            except Exception as error:
                LOG.exception('3D workspace render failed for %s', self.folder)
                if self.requested_folder == self.folder and self.requested_revision == self.scene_revision:
                    self.scene = None
                    self.capture_button.configure(state='disabled')
                    self.status.configure(text=f"{self.t('ed_preview_error')} {error}")
            self.future = None
            if self.turntable.get() and self.scene is not None:
                self.camera = replace(self.camera, yaw=(self.camera.yaw + 8) % 360)
                self.request()
        if self.dirty and self.future is None:
            self.dirty = False
            size = max(128, min(256 if self.dragging else 512, self.canvas.winfo_width(), self.canvas.winfo_height()))
            self.status.configure(text=self.t('working'))
            self.requested_folder = self.folder
            self.requested_revision = self.scene_revision
            index = self.mesh_index if self.scene and self.isolated.get() else None
            self.future = self.pool.submit(self.render, self.folder, self.scene, self.camera, size, self.mode, self.scene_factory, index, self.light_dir)
        self.tick = self.win.after(30, self.poll)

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
