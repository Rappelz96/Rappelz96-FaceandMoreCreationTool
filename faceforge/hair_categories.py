"""Hairstyle categories of the user's own choice in the Hair Studio (crew cut, fade, mullet ...).

The category is the one the asset browser already stores per face (Data/asset-library.json); nothing about the
face or the game files changes.  An extension of the Hair Studio panel: hair_studio_ui.py itself stays as it is
(the updaters of 0.87 do not accept a changed one)."""
import json
from tkinter import ttk

from . import asset_catalog as catalog
from . import hair_studio
from .asset_browser import HAIR_TYPES, STYLE_TYPES
from .hair_studio_ui import HairStudioPanel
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
            number = len(usable) if not key else sum(
                1 for r in usable if catalog.matches(r, '', 'hair', key, '', self.preferences))
            if number or not key or key == chosen:
                names.append(f'{name} ({number})')
                keys.append(key)
        self.category_keys = tuple(keys)
        self.category.configure(values=names)
        self.category.current(keys.index(chosen))

    def describe(self, record):
        text, key = super().describe(record), self.own_category(record)
        if not key:
            return text
        title = 'hair_cat_suggested' if category_of(record, self.preferences)[1] else 'hair_cat_own'
        return f"{text}\n{self.t(title)}: {self.label(key)}"

    def show_state(self):              # picking, undo, redo, discard and another face end up here
        super().show_state()
        self.show_own()
