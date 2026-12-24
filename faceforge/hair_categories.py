"""Hairstyle categories of the user's own choice in the Hair Studio (crew cut, fade, mullet ...).

The category is the one the asset browser already stores per face (Data/asset-library.json); nothing about the
face or the game files changes.  An extension of the Hair Studio panel: hair_studio_ui.py itself stays as it is
(the updaters of 0.87 do not accept a changed one)."""
import json
import random
from tkinter import ttk

from . import hair_same
from . import asset_catalog as catalog
from . import hair_editor, hair_studio
from .asset_browser import HAIR_TYPES, STYLE_TYPES
from .hair_studio_ui import PAGE, HairStudioPanel
from .hair_suggest import category_of


class CategorizedHairStudio(HairStudioPanel):
    def build_widgets(self):
        super().build_widgets()
        row = ttk.Frame(self.favourite_button.master)
        row.pack(fill='x', pady=1, after=self.favourite_button)
        ttk.Label(row, text=self.t('hair_cat_own')).pack(anchor='w')
        self.own_box = ttk.Combobox(row, state='disabled',
                                    values=[self.t('hair_cat_none')] + [self.label(k) for k in STYLE_TYPES])
        self.own_box.pack(fill='x')
        self.own_box.bind('<<ComboboxSelected>>', lambda _e: self.assign())
        self.build_editor()

    # ------------------------------------------------------------ hair editor
    def build_editor(self):
        """One box per feature above the gallery; impossible combinations cannot be chosen."""
        self.choices, self.editor_values, self.editor_boxes = {}, {}, {}
        self.editor_header = ttk.Button(self.gallery.master, command=self.toggle_editor)
        self.editor_header.pack(fill='x', pady=(4, 2), before=self.gallery)
        frame = self.editor_frame = ttk.Frame(self.gallery.master, padding=4)     # folded away until opened
        frame.columnconfigure(1, weight=1)
        for row, field in enumerate(hair_editor.FIELDS):
            ttk.Label(frame, text=self.t('hed_' + field)).grid(row=row, column=0, sticky='w', padx=(0, 6))
            box = ttk.Combobox(frame, state='readonly', width=16)
            box.grid(row=row, column=1, sticky='ew', pady=1)
            box.bind('<<ComboboxSelected>>', lambda _e, f=field: self.choose(f))
            self.editor_boxes[field] = box
        buttons = ttk.Frame(frame)
        buttons.grid(row=len(hair_editor.FIELDS), column=0, columnspan=2, sticky='ew', pady=(4, 0))
        ttk.Button(buttons, text=self.t('hed_random'), command=self.random_style).pack(side='left', fill='x', expand=True)
        ttk.Button(buttons, text=self.t('hed_reset'), command=self.reset_editor).pack(side='left', fill='x', expand=True)
        self.title_editor()

    def toggle_editor(self):
        if self.editor_frame.winfo_manager():
            self.editor_frame.pack_forget()
        else:
            self.editor_frame.pack(fill='x', before=self.gallery)
        self.title_editor()

    def title_editor(self):
        """The header also tells how many fields filter while the editor is folded away."""
        arrow = '\u25be' if self.editor_frame.winfo_manager() else '\u25b8'
        active = sum(1 for v in self.choices.values() if v)
        self.editor_header.configure(text=f"{arrow} {self.t('hed_title')}" + (f' ({active})' if active else ''))

    def value_label(self, value):
        if value in ('normal', 'not_tied'):
            return self.t('hed_' + value)
        return self.t('hair_cat_' + value)

    def show_editor(self):
        usable = [r for r in self.records.values() if hair_studio.usable(r, self.ws.folder.name)]
        self.choices, offered = hair_editor.options(usable, self.preferences, self.choices)
        tiles = hair_same.collapse(usable, self.preferences)[0]          # count what the gallery shows
        for field, box in self.editor_boxes.items():
            number = hair_editor.counts(tiles, self.preferences, self.choices, field)
            self.editor_values[field] = ('',) + offered[field]
            box.configure(values=[self.t('hed_any')] + [f'{self.value_label(v)} ({number[v]})' for v in offered[field]],
                          state='readonly' if offered[field] else 'disabled')
            box.current(self.editor_values[field].index(self.choices.get(field, '')))
        self.title_editor()

    def choose(self, field):
        self.choices[field] = self.editor_values[field][self.editor_boxes[field].current()]
        self.filter_changed()

    def reset_editor(self):
        self.choices = {}
        self.filter_changed()

    def random_style(self):
        rows = self.rows()
        if rows:
            self.pick(random.choice(rows))

    def rows(self):
        choices = getattr(self, 'choices', {})
        found = [r for r in super().rows() if hair_editor.fits(hair_editor.tags(r, self.preferences), choices)]
        shown, self.same = hair_same.collapse(found, self.preferences, keep=(self.state.get('donor'),))
        return shown

    same = {}          # {record key: ids with the identical hairstyle}, set by rows()

    def draw(self):
        super().draw()
        rows = self.rows()[self.page * PAGE:(self.page + 1) * PAGE]
        for index, record in enumerate(rows):
            if record['key'] in self.same and index in self.cells:
                button = self.cells[index]
                button.configure(text=f"{button.cget('text')} +{len(self.same[record['key']])}")

    def label(self, key):
        return self.t('hair_cat_' + key) if key in STYLE_TYPES else key

    def own_category(self, record):
        return category_of(record, self.preferences)[0]

    def show_own(self):
        """The box shows the category of the picked donor (a free text from the asset browser as it is)."""
        if not self.donor:
            self.own_box.set('')
            self.own_box.configure(state='disabled')
            return
        key = self.own_category(self.donor)
        self.own_box.configure(state='readonly')
        self.own_box.set(self.label(key) if key else self.t('hair_cat_none'))

    def assign(self):
        index = self.own_box.current()
        if not self.donor or index < 0:
            return
        state = catalog.read_dict(self.preference_file)           # the asset tab writes the same file
        state.setdefault(self.donor['key'], {})['category'] = STYLE_TYPES[index - 1] if index else ''
        try:
            self.preference_file.parent.mkdir(parents=True, exist_ok=True)
            temp = self.preference_file.with_suffix('.tmp')
            temp.write_text(json.dumps(state, indent=2, ensure_ascii=False), 'utf-8')
            temp.replace(self.preference_file)
        except OSError as error:
            self.info.configure(text=self.t('hs_problem', e=error))
            return
        self.preferences = state
        self.info.configure(text=self.describe(self.donor))
        self.count_categories()
        self.filter_changed()

    def filter_changed(self):
        self.preferences = catalog.read_dict(self.preference_file)      # assignments made in the asset browser
        if hasattr(self, 'editor_boxes'):
            self.show_editor()
        super().filter_changed()
        self.show_own()

    def count_categories(self):
        """The filter list with numbers; a category without any style is left out."""
        index = self.category.current()
        chosen = self.category_keys[index] if 0 <= index < len(self.category_keys) else ''
        usable = [r for r in self.records.values() if hair_studio.usable(r, self.ws.folder.name)]
        names, keys = [], []
        for key in ('',) + tuple(HAIR_TYPES):
            name = self.t('hair_cat_all') if not key else self.t('ab_beard' if key == 'beard' else 'hair_cat_' + key)
            number = len(hair_same.collapse(usable if not key else
                [r for r in usable if catalog.matches(r, '', 'hair', key, '', self.preferences)])[0])
            if number or not key or key == chosen:
                names.append(f'{name} ({number})')
                keys.append(key)
        self.category_keys = tuple(keys)
        self.category.configure(values=names)
        self.category.current(keys.index(chosen))

    def describe(self, record):
        text, key = super().describe(record), self.own_category(record)
        if record['key'] in self.same:
            text += '\n' + self.t('hair_same', ids=', '.join(self.same[record['key']]))
        if not key:
            return text
        title = 'hair_cat_suggested' if category_of(record, self.preferences)[1] else 'hair_cat_own'
        return f"{text}\n{self.t(title)}: {self.label(key)}"

    def show_state(self):              # picking, undo, redo, discard and another face end up here
        super().show_state()
        self.show_own()
