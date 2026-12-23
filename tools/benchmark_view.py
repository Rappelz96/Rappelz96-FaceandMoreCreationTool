"""Times the 3D view on one face folder: loading, a turning view and the sharp resting views.

    python tools/benchmark_view.py <face folder> [--profile] [--pictures <folder>]

The pictures of the fixed views can be kept and compared pixel by pixel before and after a change."""
import argparse
import cProfile
import os
import pstats
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from faceforge import gpu_raster                     # noqa: E402
from faceforge.model_viewer import Camera, Scene     # noqa: E402

SIZES = (384, 1024, 1600)          # while turning, resting, sharpest step


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('folder')
    ap.add_argument('--profile', action='store_true')
    ap.add_argument('--pictures')
    a = ap.parse_args()
    start = time.perf_counter()
    scene = Scene(a.folder)
    try:
        scene.load_groups()
    except Exception:                                # noqa: BLE001 (no hair groups: nothing to time)
        pass
    print(f'load            {1000 * (time.perf_counter() - start):8.0f} ms')
    start = time.perf_counter()
    scene.render(Camera(), 384, 'textured')
    print(f'first picture   {1000 * (time.perf_counter() - start):8.0f} ms   card: {gpu_raster.renderer_name()}')
    profile = cProfile.Profile() if a.profile else None
    if profile:
        profile.enable()
    for mode in ('textured', 'material'):
        for size in SIZES:
            times = []
            for yaw in range(0, 360, 45 if size > 384 else 15):
                start = time.perf_counter()
                scene.render(Camera(yaw=yaw), size, mode)
                times.append(1000 * (time.perf_counter() - start))
            print(f'{mode:9} {size:5}  {np.median(times):8.1f} ms median  {max(times):8.1f} ms worst  '
                  f'{1000 / np.median(times):5.1f} pictures/s')
    if profile:
        profile.disable()
        pstats.Stats(profile).sort_stats('tottime').print_stats(14)
    if a.pictures:
        os.makedirs(a.pictures, exist_ok=True)
        for yaw, pitch in ((0, 0), (45, 0), (180, 0), (-30, 25)):
            for mode in ('textured', 'material'):
                scene.render(Camera(yaw=yaw, pitch=pitch), 1024, mode).save(
                    os.path.join(a.pictures, f'{mode}_{yaw}_{pitch}.png'))


if __name__ == '__main__':
    main()
