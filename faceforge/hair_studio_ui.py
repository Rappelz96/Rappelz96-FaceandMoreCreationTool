"""The Hair Studio tab of the 3D workspace: pick a hairstyle from the face library, see it on the open face at
once, adjust colours, keep presets and save a copy.  Built when the tab is opened for the first time."""
import queue
import shutil
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, simpledialog, ttk

from PIL import Image, ImageTk

from . import hair_same
from . import asset_catalog as catalog
from . import hair_presets, hair_studio, hairmatch
from .asset_browser import HAIR_TYPES
from .options import COLOURS, colour_label

PAGE, COLUMNS, THUMB = 6, 2, 108
COLOUR_FILTERS = ('dark', 'brown', 'light', 'red', 'grey')
VIEW_BUTTONS = (('3d_front', 0), ('3d_left', 2), ('3d_back', 1))
PREVIEW_DELAY = 350        # ms without a further change before the face is rebuilt


class HairStudioPanel(ttk.Frame):
    same = {}          # {record key: ids with the identical hairstyle}, set by the list
    def __init__(self, parent, workspace, root_dir=None):
        super().__init__(parent)
        self.ws, self.t = workspace, workspace.t
        self.lang = getattr(getattr(self.t, '__self__', None), 'cfg', {}).get('lang', 'de')
        root_dir = Path(root_dir or hairmatch.ROOT)
        self.cache = root_dir / 'cache' / 'asset-library'
        self.preference_file = root_dir / 'Data' / 'asset-library.json'
        self.records = catalog.read_dict(self.cache / 'index.json')
        self.preferences = catalog.read_dict(self.preference_file)
        self.work = Path(tempfile.mkdtemp(prefix='faceforge-hairstudio-'))
        self.queue = queue.SimpleQueue()
        self.history = hair_studio.History()
        self.state = dict(hair_studio.DEFAULT_STATE)
        self.face = self.ws.folder            # the face the choices belong to
        self.donor = None
        self.result = None                    # folder of the previewed copy
        self.shown_factory = None
        self.page = self.generation = self.build_number = 0
        self.photos = []
        self.cells = {}
        self.timer = None
        self.busy = False
        self.ref_uv = None
        self.build_widgets()
        self.bind('<Destroy>', self.cleanup, add='+')
        self.after(60, self.poll)
        self.filter_changed()

    # ------------------------------------------------------------------ layout
    def combo(self, parent, names, command, **pack):
        box = ttk.Combobox(parent, state='readonly', values=list(names))
        if names:
            box.current(0)
        box.pack(**(pack or dict(fill='x', pady=1)))
        box.bind('<<ComboboxSelected>>', lambda _e: command())
        return box

    def build_widgets(self):
        from .ui_style import scroll_column
        body = scroll_column(self, side='left', fill='both')
        t = self.t
        self.query = tk.StringVar(self)
        entry = ttk.Entry(body, textvariable=self.query)
        entry.pack(fill='x', pady=1)
        entry.bind('<KeyRelease>', lambda _e: self.filter_changed())
        self.category_keys = ('',) + tuple(HAIR_TYPES)
        self.category = self.combo(body, [t('hair_cat_all')], self.filter_changed)
        row = ttk.Frame(body)
        row.pack(fill='x')
        self.colour_filter_keys = ('',) + COLOUR_FILTERS
        self.colour_filter = self.combo(row, [t('hair_cat_all')] + [t('ab_' + k) for k in COLOUR_FILTERS],
                                        self.filter_changed, side='left', fill='x', expand=True)
        self.sort = self.combo(row, [t('hst_sort_id'), t('hst_sort_length'), t('hst_sort_colour')],
                               self.filter_changed, side='left', fill='x', expand=True)
        self.only_favourites = tk.BooleanVar(self, False)
        ttk.Checkbutton(body, text=t('hst_favourites'), variable=self.only_favourites,
                        command=self.filter_changed).pack(anchor='w')
        self.gallery = ttk.Frame(body)
        self.gallery.pack(fill='x')
        nav = ttk.Frame(body)
        nav.pack(fill='x')
        ttk.Button(nav, text='<', width=3, command=lambda: self.move(-1)).pack(side='left')
        self.page_label = ttk.Label(nav, text='', anchor='center')
        self.page_label.pack(side='left', fill='x', expand=True)
        ttk.Button(nav, text='>', width=3, command=lambda: self.move(1)).pack(side='left')
        self.info = ttk.Label(body, text='', wraplength=270, justify='left')
        self.info.pack(fill='x', pady=4)
        self.favourite_button = ttk.Button(body, text='☆', width=3, command=self.toggle_favourite)
        self.favourite_button.pack(anchor='w')
        ttk.Button(body, text=t('hst_remove'), command=self.remove_hair).pack(fill='x', pady=1)
        self.hidden = tk.BooleanVar(self, False)
        ttk.Checkbutton(body, text=t('hst_hide'), variable=self.hidden, command=self.apply_hidden).pack(anchor='w')
        views = ttk.Frame(body)
        views.pack(fill='x')
        for key, index in VIEW_BUTTONS:
            ttk.Button(views, text=t(key), command=lambda i=index: self.ws.view(i)).pack(side='left', fill='x', expand=True)
        ttk.Button(views, text='¾', width=3, command=lambda: self.ws.view(7)).pack(side='left')

        colours = ttk.LabelFrame(body, text=t('hs_colour'), padding=4)
        colours.pack(fill='x', pady=(6, 0))
        self.colour_keys = [key for key, *_ in COLOURS]
        names = [colour_label(k, self.lang) if k else t('hs_keep') for k in self.colour_keys]
        self.colour_names = names
        self.colour = self.combo(colours, names + [t('hs_custom')], lambda: self.colour_picked('colour', self.colour))
        self.beard = tk.BooleanVar(self, False)
        ttk.Checkbutton(colours, text=t('hs_beard'), variable=self.beard, command=self.changed).pack(anchor='w')
        ttk.Label(colours, text=t('pack_beard_colour')).pack(anchor='w')
        self.beard_colour = self.combo(colours, names + [t('hs_custom')],
                                       lambda: self.colour_picked('beard_colour', self.beard_colour))
        self.sliders = {}
        for key, (low, high) in hair_studio.TUNE_LIMITS.items():
            ttk.Label(colours, text=t('hst_' + key)).pack(anchor='w')
            variable = tk.DoubleVar(self, hair_studio.TUNE_DEFAULTS[key])
            scale = ttk.Scale(colours, from_=low, to=high, variable=variable)
            scale.pack(fill='x')
            scale.bind('<ButtonRelease-1>', lambda _e: self.changed())
            scale.bind('<KeyRelease>', lambda _e: self.changed())
            self.sliders[key] = variable

        place = ttk.LabelFrame(body, text=t('hair_adjust_title'), padding=4)
        place.pack(fill='x', pady=(6, 0))
        self.places = {}
        labels = dict(dx=t('hair_adjust_move') + ' X', dy='Y', dz='Z', scale=t('hair_adjust_scale'),
                      turn_x=t('hair_adjust_tilt'), turn_y=t('hair_adjust_turn'))
        for key, (low, high) in hair_studio.MOVE_LIMITS.items():
            ttk.Label(place, text=labels[key]).pack(anchor='w')
            variable = tk.DoubleVar(self, hair_studio.MOVE_DEFAULTS[key])
            scale = ttk.Scale(place, from_=low, to=high, variable=variable)
            scale.pack(fill='x')
            scale.bind('<ButtonRelease-1>', lambda _e: self.changed())
            scale.bind('<KeyRelease>', lambda _e: self.changed())
            self.places[key] = variable

        steps = ttk.Frame(body)
        steps.pack(fill='x', pady=(6, 1))
        ttk.Button(steps, text=t('sculpt_undo'), command=lambda: self.step(-1)).pack(side='left', fill='x', expand=True)
        ttk.Button(steps, text=t('sculpt_redo'), command=lambda: self.step(1)).pack(side='left', fill='x', expand=True)
        ttk.Button(body, text=t('hst_discard'), command=self.discard).pack(fill='x', pady=1)
        ttk.Button(body, text=t('hs_write'), style='Accent.TButton', command=self.save).pack(fill='x', pady=1)
        hint = ttk.Label(body, text=t('hst_note'), style='Hint.TLabel', wraplength=270, justify='left')
        hint.pack(fill='x', pady=4)

        presets = ttk.LabelFrame(body, text=t('hs_preset'), padding=4)
        presets.pack(fill='x', pady=(4, 0))
        self.preset_box = ttk.Combobox(presets, state='readonly')
        self.preset_box.pack(fill='x')
        for pair in ((('hs_preset_load', self.load_preset), ('hst_save', self.save_preset)),
                     (('hst_rename', self.rename_preset), ('hst_duplicate', self.duplicate_preset)),
                     (('hst_delete', self.delete_preset),),
                     (('hst_import', self.import_presets), ('hst_export', self.export_presets))):
            line = ttk.Frame(presets)
            line.pack(fill='x')
            for key, command in pair:
                ttk.Button(line, text=t(key), command=command).pack(side='left', fill='x', expand=True)
        self.refresh_presets()
        if not self.records:
            self.info.configure(text=t('hs_no_library'))

    # ------------------------------------------------------------------ gallery
    def rows(self):
        found = hair_studio.styles(self.records.values(), self.ws.folder.name, self.query.get().strip(),
                                   self.category_keys[max(0, self.category.current())],
                                   self.colour_filter_keys[max(0, self.colour_filter.current())], self.preferences,
                                   self.only_favourites.get(), hair_studio.SORTS[max(0, self.sort.current())])
        shown, self.same = hair_same.collapse(found, self.preferences, keep=(self.state.get('donor'),))
        return shown

    def count_categories(self):
        usable = [r for r in self.records.values() if hair_studio.usable(r, self.ws.folder.name)]
        names = []
        for key in self.category_keys:
            name = self.t('hair_cat_all') if not key else self.t('ab_beard' if key == 'beard' else 'hair_cat_' + key)
            number = len(hair_same.collapse(usable if not key else
                                             [r for r in usable if catalog.matches(r, '', 'hair', key, '', {})])[0])
            names.append(f'{name} ({number})')
        index = max(0, self.category.current())
        self.category.configure(values=names)
        self.category.current(index)

    def filter_changed(self):
        self.page = 0
        self.count_categories()
        self.draw()

    def move(self, offset):
        pages = max(1, -(-len(self.rows()) // PAGE))
        self.page = min(max(self.page + offset, 0), pages - 1)
        self.draw()

    def draw(self):
        rows = self.rows()
        pages = max(1, -(-len(rows) // PAGE))
        self.page = min(self.page, pages - 1)
        self.page_label.configure(text=self.t('hs_page', a=self.page + 1, b=pages, n=len(rows)))
        for child in self.gallery.winfo_children():
            child.destroy()
        self.generation += 1
        shown = rows[self.page * PAGE:(self.page + 1) * PAGE]
        blank = ImageTk.PhotoImage(Image.new('RGBA', (THUMB, THUMB), (50, 54, 60, 255)), master=self)
        self.photos, self.cells = [blank], {}
        for index, record in enumerate(shown):
            star = '★ ' if self.preferences.get(record['key'], {}).get('favorite') else ''
            button = ttk.Button(self.gallery, image=blank, text=star + record['id'] + (f" +{len(self.same[record['key']])}" if record['key'] in self.same else ''),
                                compound='top',
                                command=lambda r=record: self.pick(r))
            button.grid(row=index // COLUMNS, column=index % COLUMNS, padx=1, pady=1)
            self.cells[index] = button
        if shown:
            threading.Thread(target=self.load_thumbnails, args=(self.generation, shown), daemon=True).start()

    def load_thumbnails(self, generation, records):
        for index, record in enumerate(records):
            if generation != self.generation:
                return
            try:
                image = catalog.donor_thumbnail(record['path'], THUMB * 2, self.cache)     # textured, cached
            except Exception:  # noqa: BLE001 (an unreadable donor is marked, not hidden)
                image = None
            self.queue.put(('thumb', generation, index, image))

    def describe(self, record):
        kinds = ', '.join(self.t('ab_beard' if k == 'beard' else 'hair_cat_' + k) for k in record.get('types', [])
                          if k in HAIR_TYPES)
        colour = record.get('colour')
        lines = [f"{record['id']} · {kinds}" if kinds else record['id']]
        if record['key'] in self.same:
            lines.append(self.t('hair_same', ids=', '.join(self.same[record['key']])))
        if colour:
            lines.append(f"{self.t('hs_colour')}: {hair_presets.to_hex([round(v) for v in colour])}")
        if record.get('beard_colour'):
            lines.append(f"{self.t('ab_beard')}: ✓")
        return '\n'.join(lines)

    def record_of(self, donor_id):
        return next((r for r in self.records.values()
                     if r.get('id') == donor_id and hair_studio.usable(r, self.ws.folder.name)), None)

    def toggle_favourite(self):
        if not self.donor:
            return
        state = catalog.read_dict(self.preference_file)           # the asset tab writes the same file
        entry = state.setdefault(self.donor['key'], {})
        entry['favorite'] = not entry.get('favorite')
        try:
            self.preference_file.parent.mkdir(parents=True, exist_ok=True)
            temp = self.preference_file.with_suffix('.tmp')
            import json
            temp.write_text(json.dumps(state, indent=2, ensure_ascii=False), 'utf-8')
            temp.replace(self.preference_file)
        except OSError as error:
            self.info.configure(text=self.t('hs_problem', e=error))
            return
        self.preferences = state
        self.favourite_button.configure(text='★' if entry['favorite'] else '☆')
        self.draw()

    # ------------------------------------------------------------------ choices
    def colour_value(self, key, box):
        index = box.current()
        if index >= len(self.colour_keys):
            return self.state.get(key) if isinstance(self.state.get(key), list) else None
        return self.colour_keys[max(0, index)] or None

    def colour_picked(self, key, box):
        if box.current() >= len(self.colour_keys):
            chosen = colorchooser.askcolor(parent=self, title=self.t('hs_pick_title'))
            if not chosen or not chosen[0]:
                self.show_state()
                return
            self.state[key] = [int(v) for v in chosen[0]]
        self.changed()

    def read_state(self):
        return hair_studio.clean_state(dict(
            donor=self.state.get('donor', ''), colour=self.colour_value('colour', self.colour), beard=self.beard.get(),
            beard_colour=self.colour_value('beard_colour', self.beard_colour),
            adjust={k: v.get() for k, v in self.sliders.items()}, move={k: v.get() for k, v in self.places.items()}))

    def show_state(self):
        for key, box in (('colour', self.colour), ('beard_colour', self.beard_colour)):
            value = self.state.get(key)
            custom = self.t('hs_custom') + (' ' + hair_presets.to_hex(value) if isinstance(value, list) else '')
            box.configure(values=self.colour_names + [custom])
            box.current(len(self.colour_keys) if isinstance(value, list) else
                        self.colour_keys.index(value or '') if (value or '') in self.colour_keys else 0)
        self.beard.set(self.state.get('beard', False))
        adjust = self.state.get('adjust') or hair_studio.TUNE_DEFAULTS
        for key, variable in self.sliders.items():
            variable.set(adjust.get(key, hair_studio.TUNE_DEFAULTS[key]))
        move = self.state.get('move') or hair_studio.MOVE_DEFAULTS
        for key, variable in self.places.items():
            variable.set(move.get(key, hair_studio.MOVE_DEFAULTS[key]))

    def pick(self, record):
        self.donor = record
        self.state['donor'] = record['id']
        self.info.configure(text=self.describe(record))
        self.favourite_button.configure(text='★' if self.preferences.get(record['key'], {}).get('favorite') else '☆')
        self.changed()

    def remove_hair(self):
        record = next((r for r in hair_studio.styles(self.records.values(), self.ws.folder.name, category='bald')), None)
        if record is None:
            self.info.configure(text=self.t('hst_no_bald'))
            return
        self.pick(record)

    def apply_hidden(self):
        self.ws.hide_hair = self.hidden.get()
        if self.ws.scene is not None:
            self.ws.scene.hide_hair = self.ws.hide_hair
        self.ws.request()

    def changed(self):
        self.state = self.read_state()
        self.history.add(self.state)
        self.show_state()
        self.schedule_preview()

    def step(self, offset):
        self.state = self.history.step(offset)
        self.donor = self.record_of(self.state['donor']) if self.state['donor'] else None
        self.show_state()
        if self.donor:
            self.info.configure(text=self.describe(self.donor))
            self.schedule_preview()
        else:
            self.show_saved()

    # ------------------------------------------------------------------ preview
    def schedule_preview(self):
        if not self.donor:
            return
        if self.timer is not None:
            self.after_cancel(self.timer)
        self.timer = self.after(PREVIEW_DELAY, self.start_preview)

    def start_preview(self):
        self.timer = None
        if self.busy:                          # one build at a time; the newest choice follows
            self.timer = self.after(PREVIEW_DELAY, self.start_preview)
            return
        if self.ws.sculpt_modified():
            self.info.configure(text=self.t('hst_unsaved'))
            return
        face = self.ws.folder
        if not (face.is_dir() and (face / '#Win' / 'face.fpk').is_file()):
            self.info.configure(text=self.t('hst_need_face'))
            return
        self.busy = True
        self.build_number += 1
        self.ws.show_progress(self.t('hs_calc'), None)
        donor, state = self.donor['path'], dict(self.state)
        target = self.work / str(self.build_number) / face.name

        def work():
            try:
                if self.ref_uv is None:
                    self.ref_uv = hairmatch.reference_uvs(str(face))
                folder, notes = hair_studio.build_copy(face, donor, target, state, ref_uv=self.ref_uv)
                self.queue.put(('built', face, folder, notes, None))
            except Exception as error:  # noqa: BLE001 (unusable donors raise HairError)
                self.queue.put(('built', face, None, [], str(error)))
        threading.Thread(target=work, daemon=True).start()

    def built(self, face, folder, notes, error):
        self.busy = False
        self.ws.show_progress()
        if face != self.ws.folder:
            return
        if error is not None:
            self.info.configure(text=self.t('hs_problem', e=error))
            return
        def factory(folder=folder, ws=self.ws):
            from .model_viewer import Scene
            scene = Scene(folder)
            scene.hide_hair = getattr(ws, 'hide_hair', False)
            return scene
        if not self.ws.set_draft(factory, keep=True):
            self.info.configure(text=self.t('hst_unsaved'))
            return
        previous, self.result, self.shown_factory = self.result, folder, factory
        if previous and previous != folder:
            shutil.rmtree(Path(previous).parent, ignore_errors=True)
        text = self.describe(self.donor) if self.donor else ''
        if 'beard_colour' in notes:
            text += '\n' + self.t('hst_no_beard_colour')
        self.info.configure(text=text)

    def show_saved(self):
        """Back to the face as it is on disk."""
        if self.shown_factory is not None and self.ws.scene_factory is self.shown_factory:
            self.ws.scene_factory = None
            self.ws.scene_revision += 1
            self.ws.scene = None
            self.ws.request()
        self.result = self.shown_factory = None

    def discard(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
        self.donor = None
        self.state = dict(hair_studio.DEFAULT_STATE)
        self.history.add(self.state)
        self.show_state()
        self.show_saved()
        self.info.configure(text='')

    def face_changed(self):
        """The workspace shows another face: choices and preview of the old one no longer apply."""
        self.face, self.ref_uv = self.ws.folder, None
        self.donor, self.result, self.shown_factory = None, None, None
        self.state = dict(hair_studio.DEFAULT_STATE)
        self.history = hair_studio.History()
        self.show_state()
        self.filter_changed()
        self.info.configure(text='')

    def save(self):
        if not self.result or self.busy:
            self.info.configure(text=self.t('hs_none_selected'))
            return
        folder = filedialog.askdirectory(parent=self, title=self.t('tex_import_to'))
        if not folder:
            return
        destination = Path(folder) / self.ws.folder.name
        try:
            hair_studio.save_result(self.result, self.ws.folder, destination)
        except Exception as error:  # noqa: BLE001
            messagebox.showerror(self.t('hst_title'), self.t('hs_problem', e=error), parent=self)
            return
        messagebox.showinfo(self.t('hst_title'), self.t('hs_done', p=str(destination)), parent=self)
        self.ws.set_folder(destination)              # position, size and rotation can now be adjusted and saved

    # ------------------------------------------------------------------ presets
    def refresh_presets(self, pick=None):
        names = sorted(hair_presets.load())
        self.preset_box.configure(values=names)
        if pick in names:
            self.preset_box.set(pick)
        elif self.preset_box.get() not in names:
            self.preset_box.set('')

    def ask_name(self, initial=''):
        return simpledialog.askstring(self.t('hs_preset'), self.t('hst_name'), initialvalue=initial, parent=self)

    def preset_action(self, action):
        try:
            action()
        except (hair_presets.PresetError, OSError):
            self.info.configure(text=self.t('hs_preset_bad'))

    def save_preset(self):
        if not self.donor:
            self.info.configure(text=self.t('hs_none_selected'))
            return
        name = self.ask_name(self.preset_box.get())
        if not name:
            return

        def run():
            state = self.read_state()
            saved = hair_presets.save(name, self.donor['id'], state['colour'], state['beard'],
                                      beard_colour=state['beard_colour'], adjust=state['adjust'], move=state['move'])
            self.refresh_presets(saved)
            self.info.configure(text=self.t('hs_preset_saved', n=saved))
        self.preset_action(run)

    def load_preset(self):
        item = hair_presets.load().get(self.preset_box.get())
        if item is None:
            return
        record = self.record_of(item['donor'])
        if record is None:
            self.info.configure(text=self.t('hs_preset_missing', id=item['donor']))
            return
        self.state = hair_studio.clean_state(item)
        self.show_state()
        self.pick(record)

    def copy_preset(self, move):
        old = self.preset_box.get()
        new = self.ask_name(old) if old else None
        if new:
            self.preset_action(lambda: self.refresh_presets(hair_presets.copy(old, new, move=move)))

    def rename_preset(self):
        self.copy_preset(True)

    def duplicate_preset(self):
        self.copy_preset(False)

    def delete_preset(self):
        name = self.preset_box.get()
        if name and messagebox.askyesno(self.t('hs_preset'), f"{self.t('hst_delete')}: {name}?", parent=self):
            self.preset_action(lambda: (hair_presets.delete(name), self.refresh_presets()))

    def import_presets(self):
        source = filedialog.askopenfilename(parent=self, filetypes=[('JSON', '*.json')])
        if source:
            def run():
                count = hair_presets.import_file(source)
                self.refresh_presets()
                self.info.configure(text=self.t('hst_imported', n=count))
            self.preset_action(run)

    def export_presets(self):
        target = filedialog.asksaveasfilename(parent=self, defaultextension='.json', filetypes=[('JSON', '*.json')])
        if target:
            self.preset_action(lambda: hair_presets.export_file(target))

    # ------------------------------------------------------------------ plumbing
    def poll(self):
        try:
            while True:
                kind, *data = self.queue.get_nowait()
                if kind == 'thumb':
                    generation, index, image = data
                    button = self.cells.get(index)
                    if generation == self.generation and button is not None and button.winfo_exists():
                        if image is None:
                            button.configure(text=button.cget('text') + ' ⚠')
                        else:
                            photo = ImageTk.PhotoImage(image.convert('RGBA').resize((THUMB, THUMB)), master=self)
                            self.photos.append(photo)
                            button.configure(image=photo)
                else:
                    self.built(*data)
        except queue.Empty:
            pass
        if self.ws.folder != self.face:
            self.face_changed()
        if self.winfo_exists():
            self.after(80 if self.busy else 200, self.poll)

    def cleanup(self, event):
        if event.widget is self:
            self.generation += 1
            shutil.rmtree(self.work, ignore_errors=True)
