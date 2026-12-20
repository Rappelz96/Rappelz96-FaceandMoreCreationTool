"""Measure load time, render time and memory of the 3D viewer (read-only).

    python -B tools/benchmark.py <face folder or FPK/FMDL> [--sizes 256 512] [--repeat 3] [--json out.json]

Nothing is written next to the face; the optional --json file must not exist yet.
Times are wall-clock milliseconds of the CPU rasterizer (median of --repeat runs)."""
import argparse
import ctypes
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

MODES = ('textured', 'solid', 'wireframe', 'material')


def process_memory_mb():
    """Working set and peak working set of this process in MB (Windows), else None."""
    if sys.platform != 'win32':
        return None

    class Counters(ctypes.Structure):
        _fields_ = [('cb', ctypes.c_ulong), ('PageFaultCount', ctypes.c_ulong),
                    ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                    ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                    ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    function = kernel.K32GetProcessMemoryInfo
    function.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
    function.restype = ctypes.c_int
    if not function(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        return None
    return {'working_set_mb': round(counters.WorkingSetSize / 2 ** 20, 1),
            'peak_mb': round(counters.PeakWorkingSetSize / 2 ** 20, 1)}


def timed(function, repeat):
    """Median milliseconds of repeat calls and the last result."""
    samples, result = [], None
    for _ in range(max(1, repeat)):
        start = time.perf_counter()
        result = function()
        samples.append((time.perf_counter() - start) * 1000)
    return round(statistics.median(samples), 1), result


def measure(make_scene, sizes=(256, 512), repeat=3, modes=MODES):
    """make_scene() -> Scene.  Returns a plain dict of measurements."""
    from faceforge.model_viewer import Camera
    before = process_memory_mb()
    load_ms, scene = timed(make_scene, 1)
    report = {'load_ms': load_ms, 'vertices': int(len(scene.pos)), 'triangles': int(len(scene.faces)),
              'memory_before': before, 'memory_after_load': process_memory_mb(), 'render_ms': {}}
    camera = Camera()
    for mode in modes:
        for size in sizes:
            report['render_ms'][f'{mode}@{size}'] = timed(lambda: scene.render(camera, size, mode), repeat)[0]
    report['memory_after_render'] = process_memory_mb()
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('face')
    parser.add_argument('--sizes', type=int, nargs='+', default=[256, 512])
    parser.add_argument('--repeat', type=int, default=3)
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    from faceforge.model_viewer import Scene
    report = measure(lambda: Scene(args.face), args.sizes, args.repeat)
    report['face'] = Path(args.face).name
    text = json.dumps(report, indent=2)
    print(text)
    if args.json:
        with open(args.json, 'x', encoding='utf-8') as output:      # never overwrites
            output.write(text)


if __name__ == '__main__':
    main()
