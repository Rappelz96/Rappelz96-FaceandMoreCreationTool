"""Floating view chips (top right) and icon toolbar (bottom centre) placed over a 3D canvas.

Widgets are placed on the canvas with place(), so they survive canvas.delete('all').
All labels reuse existing texts (3d_front, 3d_left, 3d_right, 3d_top, reset, 3d_wireframe, 3d_png).
"""
import tkinter as tk
from tkinter import ttk

from .shell import Tooltip

CHIPS = (('3d_front', 0), ('3d_left', 2), ('3d_right', 3), ('3d_top', 4))   # indices into model_viewer.VIEWS


class ViewportOverlay:
    def __init__(self, canvas, translate, view, reset, zoom, wireframe, png):
        self.t = translate
        self.view = view
        self.chips = {}
        self.active = None
        bar = ttk.Frame(canvas, style='Overlay.TFrame', padding=3)
        bar.place(relx=1.0, x=-10, y=10, anchor='ne')
        for key, index in CHIPS:
            button = ttk.Button(bar, text=self.t(key), style='Chip.TButton',
                                command=lambda i=index: self.choose(i))
            button.pack(side='left', padx=1)
            self.chips[index] = button
        tools = ttk.Frame(canvas, style='Overlay.TFrame', padding=3)
        tools.place(relx=0.5, rely=1.0, y=-10, anchor='s')
        self.wire = None
        for glyph, key, command in (('\u27f3', 'reset', reset), ('\uff0b', None, lambda: zoom(1.25)),
                                    ('\uff0d', None, lambda: zoom(0.8)), ('\u25a6', '3d_wireframe', wireframe),
                                    ('\u2913', '3d_png', png)):
            button = ttk.Button(tools, text=glyph, style='Icon.TButton', width=3, command=command)
            button.pack(side='left', padx=1)
            if key:
                Tooltip(button, self.t(key))
            if glyph == '\u2913':
                self.png_button = button
        self.frames = (bar, tools)

    def choose(self, index):
        self.set_active(index)
        self.view(index)

    def set_active(self, index):
        self.active = index
        for i, button in self.chips.items():
            button.configure(style='ChipActive.TButton' if i == index else 'Chip.TButton')
