"""Hardware selection for existing OpenCV and ONNX workloads, with CPU fallback."""
from dataclasses import dataclass
import os
import time


DEFAULTS = dict(mode='auto', cpu_threads=0, cache_mb=256, gpu_memory_mb=0,
                energy_saving=False, background=True, animations=True, monitor=False, view_quality='best',
                preset='auto')
# What a preset sets. Built faces are the same with every preset: only the program's own views and caches change.
PRESETS = {'low': dict(view_quality='fast', cache_mb=128),
           'balanced': dict(view_quality='balanced', cache_mb=256),
           'high': dict(view_quality='best', cache_mb=512)}
VIEW_QUALITIES = ('fast', 'balanced', 'best')   # 3D view: quick pictures / a sharper one after the pause / the sharpest, in steps
_auto_choices = {}
_last_backend = '—'
GPU_PROVIDERS = ('CUDAExecutionProvider', 'DmlExecutionProvider', 'ROCMExecutionProvider')


def options(values=None):
    cfg = dict(DEFAULTS, **(values or {}))
    if cfg['mode'] not in ('auto', 'cpu', 'gpu'):
        cfg['mode'] = 'auto'
    if cfg['view_quality'] not in VIEW_QUALITIES:
        cfg['view_quality'] = DEFAULTS['view_quality']
    if cfg['preset'] not in ('auto', 'custom', *PRESETS):
        cfg['preset'] = 'auto'
    for key, minimum, maximum in (('cpu_threads', 0, 64), ('cache_mb', 32, 4096), ('gpu_memory_mb', 0, 65536)):
        try:
            cfg[key] = max(minimum, min(maximum, int(cfg[key])))
        except (TypeError, ValueError):
            cfg[key] = DEFAULTS[key]
    return cfg


def video_memory():
    """Memory of the largest graphics card in bytes as the Windows driver reports it; 0 when unknown."""
    best = 0
    try:
        import winreg
        base = r'SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
        for index in range(16):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f'{base}\\{index:04d}') as key:
                    value = winreg.QueryValueEx(key, 'HardwareInformation.qwMemorySize')[0]
            except OSError:
                continue
            best = max(best, value if isinstance(value, int) else int.from_bytes(value, 'little'))
    except (ImportError, ValueError, TypeError):
        pass
    return best


def pc_class(cores, ram, vram, width):
    """'low', 'balanced' or 'high'. Unknown values (0) never make a PC look stronger."""
    gib = 1024**3
    if cores <= 4 or 0 < ram <= 8.5 * gib:
        return 'low'
    if cores >= 8 and ram >= 15 * gib and vram >= 3.5 * gib and width >= 1600:
        return 'high'
    return 'balanced'


def detect_class(screen_width):
    """Looked at once per start; reads Windows only, loads no image or AI library."""
    return pc_class(os.cpu_count() or 1, physical_memory()[1], video_memory(), screen_width)


def with_preset(stored, detected):
    """The stored settings with their preset filled in. Settings saved before presets existed follow the
    PC when their preset values were never changed, and stay as they are otherwise."""
    cfg = dict(stored or {})
    if stored and 'preset' not in cfg:
        changed = any(cfg.get(key, DEFAULTS[key]) != DEFAULTS[key] for key in PRESETS['high'])
        cfg['preset'] = 'custom' if changed else 'auto'
    cfg = options(cfg)
    name = detected if cfg['preset'] == 'auto' else cfg['preset']
    cfg.update(PRESETS.get(name, {}))
    return cfg


def apply(cfg):
    """Make the performance settings the ones of this process too (the 3D views read them from the environment)."""
    os.environ.update(environment(cfg))


def environment(cfg):
    cfg = options(cfg)
    return {f'FACEFORGE_PERF_{key.upper()}': str(int(value) if isinstance(value, bool) else value)
            for key, value in cfg.items()}


def current_options():
    values = {}
    for key, default in DEFAULTS.items():
        value = os.environ.get(f'FACEFORGE_PERF_{key.upper()}')
        if value is not None:
            values[key] = value == '1' if isinstance(default, bool) else value
    return options(values)


def threads(cfg=None):
    cfg = options(cfg or current_options())
    maximum = cfg['cpu_threads'] or min(8, os.cpu_count() or 1)
    return max(1, min(maximum, 2)) if cfg['energy_saving'] else max(1, maximum)


@dataclass(frozen=True)
class Hardware:
    gpu: str = ''
    gpu_memory: int = 0
    opencl: bool = False
    onnx_gpu: tuple = ()
    cpu_count: int = 1


def hardware():
    gpu, memory, available = '', 0, False
    providers = ()
    try:
        import cv2
        cv2.ocl.setUseOpenCL(True)
        if cv2.ocl.useOpenCL():
            device = cv2.ocl.Device_getDefault()
            if device.type() & cv2.ocl.Device_TYPE_GPU:
                gpu, memory, available = device.name(), int(device.globalMemSize()), True
    except Exception:
        pass
    try:
        import onnxruntime as ort
        providers = tuple(provider for provider in GPU_PROVIDERS if provider in ort.get_available_providers())
    except (ImportError, OSError):
        pass
    return Hardware(gpu, memory, available, providers, os.cpu_count() or 1)


def onnx_session(model, cfg=None, ort=None):
    if ort is None:
        import onnxruntime as ort
    cfg = options(cfg or current_options())
    session_options = ort.SessionOptions()
    session_options.log_severity_level = 3
    session_options.intra_op_num_threads = threads(cfg)
    available = ort.get_available_providers()
    if cfg['mode'] != 'cpu' and not cfg['energy_saving']:
        for provider in GPU_PROVIDERS:
            if provider not in available:
                continue
            provider_options = {}
            if provider == 'CUDAExecutionProvider' and cfg['gpu_memory_mb']:
                provider_options['gpu_mem_limit'] = cfg['gpu_memory_mb'] * 1024**2
            try:
                return ort.InferenceSession(model, session_options, providers=[(provider, provider_options), 'CPUExecutionProvider'])
            except Exception:
                continue
    return ort.InferenceSession(model, session_options, providers=['CPUExecutionProvider'])


def photo_median(rgb, cfg=None, cv=None):
    """Use the GPU only when selected or when a measured automatic choice is faster."""
    global _last_backend
    import numpy as np
    from PIL import Image, ImageFilter
    cfg = options(cfg or current_options())
    if cv is None:
        try:
            import cv2 as cv
        except ImportError:
            _last_backend = 'Pillow CPU'
            return np.asarray(Image.fromarray(rgb).filter(ImageFilter.MedianFilter(3))), _last_backend
    cv.setNumThreads(threads(cfg))
    pixels = rgb.shape[0] * rgb.shape[1]
    key = (pixels.bit_length(), threads(cfg), cfg['gpu_memory_mb'])
    eligible = (cfg['mode'] != 'cpu' and not cfg['energy_saving'] and
                (cfg['mode'] == 'gpu' or pixels >= 1024**2) and
                (not cfg['gpu_memory_mb'] or rgb.nbytes * 3 <= cfg['gpu_memory_mb'] * 1024**2))
    if eligible and (cfg['mode'] == 'gpu' or _auto_choices.get(key, True)):
        try:
            cv.ocl.setUseOpenCL(True)
            device = cv.ocl.Device_getDefault()
            if cv.ocl.useOpenCL() and device.type() & cv.ocl.Device_TYPE_GPU:
                start = time.perf_counter()
                gpu = cv.medianBlur(cv.UMat(rgb), 3).get()
                gpu_time = time.perf_counter() - start
                if cfg['mode'] == 'gpu' or key in _auto_choices:
                    _last_backend = 'OpenCL'
                    return gpu, _last_backend
                start = time.perf_counter()
                cpu = cv.medianBlur(rgb, 3)
                _auto_choices[key] = gpu_time < (time.perf_counter() - start) * .9 and np.array_equal(cpu, gpu)
                _last_backend = 'OpenCL' if _auto_choices[key] else 'OpenCV CPU'
                return (gpu if _auto_choices[key] else cpu), _last_backend
        except Exception:
            _auto_choices[key] = False
    try:
        _last_backend = 'OpenCV CPU'
        return cv.medianBlur(rgb, 3), _last_backend
    except Exception:
        _last_backend = 'Pillow CPU'
        return np.asarray(Image.fromarray(rgb).filter(ImageFilter.MedianFilter(3))), _last_backend


def last_backend():
    return _last_backend


def gpu_usage():
    """Optional NVIDIA telemetry; absence of the vendor tool is supported."""
    import shutil
    import subprocess
    executable = shutil.which('nvidia-smi')
    if not executable:
        return None
    try:
        result = subprocess.run([executable, '--query-gpu=utilization.gpu,memory.used', '--format=csv,noheader,nounits'],
                                capture_output=True, text=True, timeout=2, check=True,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        usage, memory = result.stdout.splitlines()[0].split(',')
        return int(usage.strip()), int(memory.strip())
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def process_memory():
    if os.name == 'nt':
        import ctypes as c
        from ctypes import wintypes
        class Counters(c.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
                (name, c.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
                'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]
        data = Counters()
        data.cb = c.sizeof(data)
        kernel = c.windll.kernel32
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        memory_info = c.windll.psapi.GetProcessMemoryInfo
        memory_info.argtypes = [wintypes.HANDLE, c.POINTER(Counters), wintypes.DWORD]
        memory_info.restype = wintypes.BOOL
        if memory_info(kernel.GetCurrentProcess(), c.byref(data), data.cb):
            return data.WorkingSetSize
    return 0


class Monitor:
    def __init__(self):
        self.previous = time.monotonic(), time.process_time()

    def sample(self):
        now = time.monotonic(), time.process_time()
        elapsed = max(now[0] - self.previous[0], .001)
        cpu = max(0., (now[1] - self.previous[1]) / elapsed * 100 / max(1, os.cpu_count() or 1))
        self.previous = now
        return cpu, process_memory() / 1024**2


def physical_memory():
    """Used and total physical memory in bytes, independent of the app limit."""
    if os.name == 'nt':
        import ctypes as c
        from ctypes import wintypes
        class Memory(c.Structure):
            _fields_ = [('length', wintypes.DWORD), ('load', wintypes.DWORD)] + [
                (name, c.c_ulonglong) for name in ('total', 'available', 'page_total', 'page_available',
                                                    'virtual_total', 'virtual_available', 'extended')]
        state = Memory()
        state.length = c.sizeof(state)
        if c.windll.kernel32.GlobalMemoryStatusEx(c.byref(state)):
            return int(state.total - state.available), int(state.total)
    try:
        total = os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
        free = os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
        return total - free, total
    except (AttributeError, OSError, ValueError):
        return 0, 0


def system_cpu_times():
    if os.name != 'nt':
        return None
    import ctypes as c
    from ctypes import wintypes
    idle, kernel, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
    if not c.windll.kernel32.GetSystemTimes(c.byref(idle), c.byref(kernel), c.byref(user)):
        return None
    def number(value):
        return (value.dwHighDateTime << 32) + value.dwLowDateTime
    return number(idle), number(kernel) + number(user)


class SystemMonitor:
    def __init__(self):
        self.previous = system_cpu_times()

    def sample(self):
        current = system_cpu_times()
        cpu = None
        if current and self.previous and current[1] > self.previous[1]:
            cpu = max(0, min(100, 100 * (1 - (current[0] - self.previous[0]) / (current[1] - self.previous[1]))))
        self.previous = current
        used, total = physical_memory()
        ram = 100 * used / total if total else None
        return cpu, ram, used, total
