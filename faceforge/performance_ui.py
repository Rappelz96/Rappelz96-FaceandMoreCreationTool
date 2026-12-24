"""Performance preferences and an optional low-frequency process monitor."""
from concurrent.futures import ThreadPoolExecutor
from collections import deque
from queue import Empty, SimpleQueue
import tkinter as tk
from tkinter import ttk

from . import performance, storage


class SettingsPanel(ttk.LabelFrame):
    def __init__(self, parent, app):
        super().__init__(parent, text=app.t('perf_title'), padding=10)
        self.app, self.t = app, app.t
        self.cfg = performance.options(app.cfg.get('performance'))
        self.modes = {self.t('perf_' + mode): mode for mode in ('auto', 'cpu', 'gpu')}
        self.mode = tk.StringVar(value=self.t('perf_' + self.cfg['mode']))
        ttk.Label(self, text=self.t('perf_mode')).grid(row=1, column=0, sticky='w')
        ttk.Combobox(self, values=list(self.modes), textvariable=self.mode, state='readonly', width=25).grid(row=1, column=1, sticky='w', padx=8)
        self.variables = {}
        for row, key, low, high in ((2, 'cpu_threads', 0, 64), (3, 'cache_mb', 32, 4096), (4, 'gpu_memory_mb', 0, 65536)):
            variable = tk.StringVar(value=self.cfg[key])
            self.variables[key] = variable
            ttk.Label(self, text=self.t('perf_' + key)).grid(row=row, column=0, sticky='w', pady=2)
            ttk.Spinbox(self, textvariable=variable, from_=low, to=high, increment=1 if key == 'cpu_threads' else 32, width=12).grid(row=row, column=1, sticky='w', padx=8)
        for index, key in enumerate(('energy_saving', 'background', 'animations', 'monitor')):
            variable = tk.BooleanVar(value=self.cfg[key])
            self.variables[key] = variable
            ttk.Checkbutton(self, text=self.t('perf_' + key), variable=variable).grid(row=5 + index // 2, column=index % 2, sticky='w')
        self.qualities = {self.t('perf_view_' + name): name for name in performance.VIEW_QUALITIES}
        self.quality = tk.StringVar(value=self.t('perf_view_' + self.cfg['view_quality']))
        ttk.Label(self, text=self.t('perf_view_quality')).grid(row=9, column=0, sticky='w', pady=(6, 0))
        ttk.Combobox(self, values=list(self.qualities), textvariable=self.quality, state='readonly',
                     width=40).grid(row=9, column=1, columnspan=2, sticky='w', padx=8, pady=(6, 0))
        self.build_preset()
        self.hardware_text = ttk.Label(self, text=self.t('perf_detecting'), wraplength=680, justify='left', style='Hint.TLabel')
        self.hardware_text.grid(row=7, column=0, columnspan=3, sticky='w', pady=6)
        self.monitor_text = ttk.Label(self, font=('Segoe UI Semibold', 10))
        self.monitor_text.grid(row=8, column=0, columnspan=3, sticky='w')
        self.storage_text = ttk.Label(self, text='')
        self.storage_text.grid(row=10, column=0, columnspan=2, sticky='w', pady=(8, 0))
        ttk.Button(self, text=self.t('perf_clear_previews'), command=self.clear_previews).grid(row=10, column=2, sticky='w', pady=(8, 0))
        self.events = SimpleQueue()
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.hardware_asked = False              # loads OpenCV and ONNX Runtime: only once the page is shown
        self.bind('<Map>', self.detect, add='+')
        self.bind('<Map>', self.measure_storage, add='+')
        self.gpu_data = None
        self.monitor_ticks = 0
        self.monitor = performance.Monitor()
        self.system_monitor = performance.SystemMonitor()
        self.device = None
        self.poll_id = self.after(500, self.poll)
        self.bind('<Destroy>', self.close, add='+')

    def build_preset(self):
        """Preset box on top: it fills the values it covers; changing one of them means "custom"."""
        detected = self.t('perf_preset_' + getattr(self.app, 'pc_class', 'high'))
        self.presets = {f"{self.t('perf_auto')} ({detected})": 'auto',
                        **{self.t('perf_preset_' + name): name for name in (*performance.PRESETS, 'custom')}}
        labels = {name: label for label, name in self.presets.items()}
        self.preset = tk.StringVar(value=labels[self.cfg['preset']])
        ttk.Label(self, text=self.t('perf_preset')).grid(row=0, column=0, sticky='w')
        box = ttk.Combobox(self, values=list(self.presets), textvariable=self.preset, state='readonly', width=40)
        box.grid(row=0, column=1, columnspan=2, sticky='w', padx=8, pady=(0, 4))
        filling = []

        def fill(*_):
            name = self.presets.get(self.preset.get(), 'custom')
            values = performance.PRESETS.get(getattr(self.app, 'pc_class', 'high') if name == 'auto' else name)
            if values:
                filling.append(True)
                self.quality.set(self.t('perf_view_' + values['view_quality']))
                self.variables['cache_mb'].set(values['cache_mb'])
                filling.pop()

        def changed(*_):
            if not filling:
                self.preset.set(labels['custom'])
        box.bind('<<ComboboxSelected>>', fill)
        self.quality.trace_add('write', changed)
        self.variables['cache_mb'].trace_add('write', changed)

    def detect(self, _event=None):
        if not self.hardware_asked:
            self.hardware_asked = True
            self.worker.submit(lambda: self.events.put(('hardware', performance.hardware())))

    def measure_storage(self, event=None):
        if event is None or event.widget is self:
            self.worker.submit(lambda: self.events.put(('storage', storage.usage())))

    def clear_previews(self):
        def work():
            storage.clear_previews()
            self.events.put(('storage', storage.usage()))
        self.worker.submit(work)

    def values(self):
        values = {key: variable.get() for key, variable in self.variables.items()}
        values['mode'] = self.modes.get(self.mode.get(), 'auto')
        values['preset'] = self.presets.get(self.preset.get(), 'custom')
        values['view_quality'] = self.qualities.get(self.quality.get(), 'best')
        return performance.options(values)

    def poll(self):
        try:
            kind, value = self.events.get_nowait()
            if kind == 'storage':
                self.storage_text.configure(text=self.t('perf_storage', **{k: f'{v / 1024**2:.0f} MB' for k, v in value.items()}))
            elif kind == 'hardware':
                self.device = value
            else:
                self.gpu_data = value
        except Empty:
            pass
        if self.device:
            gpu = self.device.gpu or self.t('perf_no_gpu')
            cfg = self.values()
            photo = 'OpenCL / CPU' if self.device.opencl and cfg['mode'] != 'cpu' and not cfg['energy_saving'] else 'CPU'
            onnx = '/'.join(self.device.onnx_gpu) if self.device.onnx_gpu and cfg['mode'] != 'cpu' and not cfg['energy_saving'] else 'CPU'
            self.hardware_text.configure(text=self.t('perf_hardware', gpu=gpu, memory=round(self.device.gpu_memory / 1024**2), cpu=self.device.cpu_count, photo=photo, neural=onnx))
        if self.variables['monitor'].get():
            cpu, ram = self.monitor.sample()
            system_cpu, system_ram, used, total = self.system_monitor.sample()
            graph = self.app.resource_graph
            if not graph.winfo_manager():
                graph.pack(before=self.app.project_notebook, fill='x', padx=12, pady=(2, 0))
            graph.add(system_cpu, self.gpu_data[0] if self.gpu_data else None, system_ram, used, total)
            self.monitor_ticks += 1
            if self.monitor_ticks % 4 == 1:
                self.worker.submit(lambda: self.events.put(('usage', performance.gpu_usage())))
            text = self.t('perf_usage', cpu=f'{cpu:.1f}', ram=f'{ram:.1f}')
            text += ' | ' + self.t('perf_active', backend=performance.last_backend())
            if self.gpu_data is not None:
                text += ' | ' + self.t('perf_gpu_usage', gpu=self.gpu_data[0], memory=self.gpu_data[1])
            self.monitor_text.configure(text=text)
        else:
            self.monitor_text.configure(text='')
            if self.app.resource_graph.winfo_manager():
                self.app.resource_graph.pack_forget()
            self.gpu_data = None
            self.monitor_ticks = 0
        self.poll_id = self.after(1500, self.poll)

    def close(self, event):
        if event.widget is self:
            self.after_cancel(self.poll_id)
            self.worker.shutdown(wait=False, cancel_futures=True)


class ResourceGraph(ttk.Frame):
    """Compact rolling system-load chart, drawn only when the monitor is enabled."""
    def __init__(self, parent, translate):
        super().__init__(parent, style='Panel.TFrame', padding=8)
        self.t = translate
        self.history = deque(maxlen=60)
        style = ttk.Style(self)
        self.background = style.lookup('Panel.TFrame', 'background')
        self.foreground = style.lookup('TLabel', 'foreground')
        self.line = style.lookup('TEntry', 'fieldbackground')
        light = int(self.foreground[1:3], 16) < 128
        self.colors = ('#1667ad', '#7651b5', '#168052') if light else ('#69bfff', '#bb9cfa', '#57d99c')
        toolbar = ttk.Frame(self, style='Panel.TFrame')
        toolbar.pack(fill='x')
        ttk.Label(toolbar, text=self.t('perf_graph'), style='Panel.TLabel', font=('Segoe UI Semibold', 10)).pack(side='left')
        self.ram_label = ttk.Label(toolbar, style='Panel.TLabel')
        self.ram_label.pack(side='right', padx=(12, 0))
        self.legend = []
        for name, color in zip(('CPU', 'GPU', 'RAM'), self.colors):
            label = ttk.Label(toolbar, text=name + ' —', style='Panel.TLabel', foreground=color)
            self.legend.append(label)
        for label in reversed(self.legend):
            label.pack(side='right', padx=6)
        self.canvas = tk.Canvas(self, height=70, width=320, background=self.background, highlightthickness=0)
        self.canvas.pack(fill='x', expand=True)
        self.canvas.bind('<Configure>', lambda _: self.draw())

    def add(self, cpu, gpu, ram, used, total):
        self.history.append((cpu, gpu, ram))
        values = ['—' if value is None else f'{value:.0f}%' for value in (cpu, gpu, ram)]
        for name, label, value in zip(('CPU', 'GPU', 'RAM'), self.legend, values):
            label.configure(text=f'{name} {value}')
        self.ram_label.configure(text=self.t('perf_graph_ram', used=used / 1024**3, total=total / 1024**3))
        self.draw()

    def draw(self):
        self.canvas.delete('all')
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        left, right, top, bottom = 35, max(36, width - 8), 5, max(6, height - 8)
        for value in (0, 50, 100):
            y = bottom - (bottom - top) * value / 100
            self.canvas.create_line(left, y, right, y, fill=self.line)
            self.canvas.create_text(4, y, text=str(value), fill=self.foreground, anchor='w', font=('Segoe UI', 8))
        for series, color in enumerate(self.colors):
            points = []
            for i, sample in enumerate(self.history):
                value = sample[series]
                if value is None:
                    if len(points) > 2:
                        self.canvas.create_line(*points, fill=color, width=2)
                    points = []
                    continue
                x = left + (right-left) * (60-len(self.history)+i) / 59
                y = bottom - (bottom-top) * max(0, min(100, value)) / 100
                points.extend((x, y))
            if len(points) > 2:
                self.canvas.create_line(*points, fill=color, width=2)
