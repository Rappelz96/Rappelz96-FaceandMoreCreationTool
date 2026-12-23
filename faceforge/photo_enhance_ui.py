"""Tkinter preview dialog for the conservative photo enhancement pipeline."""
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageOps, ImageTk


class PhotoEnhanceDialog:
    """Show a background-processed before/after preview and save a new copy."""

    def __init__(self, app, source, save_callback, saved_callback):
        self.app = app
        self.source = source
        self.save_callback = save_callback
        self.saved_callback = saved_callback
        self.win = tk.Toplevel(app.root)
        self.win.title(app.t('photo_enhance_title'))
        self.win.transient(app.root)
        from .ui_style import apply_window_size
        apply_window_size(self.win, '1120x760', center=True)
        self.win.minsize(760, min(560, self.win.winfo_screenheight() - 90))
        self.before = None
        self.after = None
        self.before_photo = None
        self.after_photo = None
        self.metadata = {}
        self.preview_strength = None
        self.busy = False
        self._closed = False
        self.strength = tk.IntVar(value=65)

        outer = ttk.Frame(self.win, padding=12)
        outer.pack(fill='both', expand=True)
        ttk.Label(outer, text=app.t('photo_enhance_desc'), wraplength=1040,
                  justify='left').pack(fill='x', pady=(0, 10))

        controls = ttk.Frame(outer)
        controls.pack(fill='x', pady=(0, 8))
        ttk.Label(controls, text=app.t('photo_enhance_natural')).pack(side='left')
        self.strength_scale = ttk.Scale(controls, from_=0, to=100, variable=self.strength,
                                        orient='horizontal', length=190)
        self.strength_scale.pack(side='left', padx=(8, 4))
        self.strength_label = ttk.Label(controls, text='65 %')
        self.strength_label.pack(side='left', padx=(0, 10))
        self.strength.trace_add('write', self._strength_changed)
        self.preview_button = ttk.Button(controls, text=app.t('photo_enhance_refresh'),
                                         command=self.refresh_preview)
        self.preview_button.pack(side='left', padx=4)
        self.ai_button = ttk.Button(controls, text=app.t('photo_enhance_ai'), state='disabled')
        self.ai_button.pack(side='left', padx=4)
        ttk.Label(outer, text=app.t('photo_enhance_ai_unavailable'), wraplength=1040,
                  justify='left').pack(fill='x', pady=(0, 8))

        previews = ttk.Frame(outer)
        previews.pack(fill='both', expand=True)
        previews.columnconfigure(0, weight=1)
        previews.columnconfigure(1, weight=1)
        previews.rowconfigure(1, weight=1)
        ttk.Label(previews, text=app.t('photo_enhance_before')).grid(
            row=0, column=0, sticky='w', padx=6, pady=(0, 4))
        ttk.Label(previews, text=app.t('photo_enhance_after')).grid(
            row=0, column=1, sticky='w', padx=6, pady=(0, 4))
        self.before_label = ttk.Label(previews, anchor='center')
        self.after_label = ttk.Label(previews, anchor='center')
        self.before_label.grid(row=1, column=0, sticky='nsew', padx=6, pady=4)
        self.after_label.grid(row=1, column=1, sticky='nsew', padx=6, pady=4)

        self.status = tk.StringVar(value=app.t('photo_enhance_processing'))
        ttk.Label(outer, textvariable=self.status, wraplength=1040).pack(fill='x', pady=(8, 3))
        self.progress = ttk.Progressbar(outer, mode='indeterminate')
        self.progress.pack(fill='x', pady=(0, 10))
        buttons = ttk.Frame(outer)
        buttons.pack(fill='x')
        ttk.Button(buttons, text=app.t('cancel'), command=self.close).pack(side='right', padx=(6, 0))
        self.save_button = ttk.Button(buttons, text=app.t('photo_enhance_save'),
                                      command=self.save_copy, state='disabled')
        self.save_button.pack(side='right')

        self.win.protocol('WM_DELETE_WINDOW', self.close)
        self.win.bind('<Escape>', lambda _event: self.close())
        self._set_busy(True)
        threading.Thread(target=self._load_and_preview, daemon=True).start()
        from .window_memory import remember
        remember(self.win, 'photo_enhance')

    def _strength_changed(self, *_args):
        current = int(float(self.strength.get()))
        self.strength_label.configure(text=f'{current} %')
        if self.after is not None and current != self.preview_strength and not self.busy:
            self.save_button.configure(state='disabled')
            self.status.set(self.app.t('photo_enhance_refresh_hint'))

    def _set_busy(self, busy):
        self.busy = bool(busy)
        state = 'disabled' if busy else 'normal'
        self.preview_button.configure(state=state)
        self.strength_scale.configure(state=state)
        self.save_button.configure(state='disabled' if busy or self.after is None else 'normal')
        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()

    def _load_and_preview(self):
        try:
            from .photocheck import open_source_image
            with open_source_image(self.source) as image:
                before = image.copy()
            self._schedule_ui(lambda: self._source_loaded(before))
        except Exception as exc:  # noqa: BLE001 - surfaced in the dialog
            self._schedule_ui(lambda error=str(exc): self._failed(error))

    def _source_loaded(self, before):
        if self._closed:
            return
        self.before = before
        self._show_image(self.before_label, self.before, 'before')
        self._run_preview()

    def refresh_preview(self):
        if self.busy or self.before is None:
            return
        self._set_busy(True)
        self.status.set(self.app.t('photo_enhance_processing'))
        self._run_preview()

    def _run_preview(self):
        strength = max(0, min(100, int(float(self.strength.get())))) / 100.0

        def work():
            try:
                from .imageprep import enhance_image
                after, metadata = enhance_image(self.before, self.app.cfg.get('performance'), strength)
                self._schedule_ui(lambda: self._preview_ready(after, metadata))
            except Exception as exc:  # noqa: BLE001 - surfaced in the dialog
                self._schedule_ui(lambda error=str(exc): self._failed(error))
        threading.Thread(target=work, daemon=True).start()

    def _preview_ready(self, image, metadata):
        if self._closed:
            return
        self.after = image
        self.metadata = metadata
        self.preview_strength = int(float(self.strength.get()))
        self._show_image(self.after_label, self.after, 'after')
        details = []
        if metadata.get('face_detected'):
            details.append(self.app.t('photo_enhance_face_detected'))
        else:
            details.append(self.app.t('photo_enhance_face_missing'))
        if metadata.get('face_shadow_correction') or metadata.get('shadow_lift', 0) > 0.1:
            details.append(self.app.t('photo_enhance_shadow_done'))
        if metadata.get('white_balance'):
            details.append(self.app.t('photo_enhance_wb_done'))
        self.status.set(' · '.join(details))
        self._set_busy(False)

    def _show_image(self, label, image, which):
        width = max(300, self.before_label.winfo_width() if self.before_label.winfo_width() > 10 else 500)
        height = max(280, self.before_label.winfo_height() if self.before_label.winfo_height() > 10 else 480)
        preview = image.convert('RGBA')
        background = Image.new('RGBA', preview.size, (38, 40, 45, 255))
        preview = Image.alpha_composite(background, preview).convert('RGB')
        preview = ImageOps.contain(preview, (width - 10, height - 10), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(preview, master=self.win)
        label.configure(image=photo)
        if which == 'before':
            self.before_photo = photo
        else:
            self.after_photo = photo

    def save_copy(self):
        if (self.busy or self.after is None or
                int(float(self.strength.get())) != self.preview_strength):
            return
        self._set_busy(True)
        self.status.set(self.app.t('photo_enhance_saving'))
        image = self.after.copy()

        def work():
            try:
                path = self.save_callback(image)
                self._schedule_ui(lambda: self._saved(path))
            except Exception as exc:  # noqa: BLE001 - surfaced in the dialog
                self._schedule_ui(lambda error=str(exc): self._failed(error))
        threading.Thread(target=work, daemon=True).start()

    def _saved(self, path):
        if self._closed:
            return
        self._closed = True
        self.win.destroy()
        self.saved_callback(path)

    def _failed(self, message):
        if self._closed:
            return
        self.after = None
        self.preview_strength = None
        self.after_label.configure(image='')
        self.after_photo = None
        self.status.set(self.app.t('photo_enhance_error', error=message))
        self._set_busy(False)

    def _schedule_ui(self, callback):
        try:
            if not self._closed and self.win.winfo_exists():
                self.win.after(0, callback)
        except tk.TclError:
            pass

    def close(self):
        self._closed = True
        try:
            self.win.destroy()
        except tk.TclError:
            pass
