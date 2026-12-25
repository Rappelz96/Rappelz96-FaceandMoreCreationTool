"""Spread a long read of many face folders over several processes, so that more than one processor core works on it.

Only for big amounts: every process has to start first and takes its own memory.  The performance setting limits the
number (power saving: none), and so does the free memory.  If processes cannot be used, the work is simply done here."""
import multiprocessing
import os
import threading
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool

from . import performance

WORTH_IT = 300                  # fewer folders are read faster without starting processes
PER_PROCESS = 512 * 1024**2     # memory one reading process is allowed for
CHUNK = 12


def processes(count, limit=None, free=None):
    """Number of processes to read `count` folders with; 0 = read them in this process."""
    cfg = performance.current_options()
    if count < WORTH_IT or cfg['energy_saving']:
        return 0
    number = min(performance.threads(cfg), limit or 64)
    if free is None:
        used, total = performance.physical_memory()
        free = total - used
    if free:
        number = min(number, int(free / 2 // PER_PROCESS))
    return number if number >= 3 else 0


FACES_AT_ONCE = 4
FACE_MEMORY = 2 * 1024**3       # measured: about this much more for every face built at the same time


def faces(commands, stored=None, free=None, cores=None):
    """How many of these build commands may run at the same time; 1 = one after another.

    Only plain face builds with their own folder or ID: "best of 8" already fills the cores and the memory itself."""
    cfg = performance.options(stored)
    targets = set()
    for cmd in commands:
        args = [str(arg) for arg in cmd]
        if not any(arg.endswith('photo2face.py') for arg in args) or '--best-of' in args:
            return 1
        targets.add((os.path.normcase(args[args.index('--out') + 1]), args[args.index('--id') + 1]))
    if cfg['energy_saving'] or len(targets) < len(commands):
        return 1
    if free is None:
        used, total = performance.physical_memory()
        free = total - used
    cores = cfg['cpu_threads'] or cores or os.cpu_count() or 1
    return max(1, min(FACES_AT_ONCE, len(commands), cores // 4, int(free / 2 // FACE_MEMORY)))


def _end_with_parent():
    """"Stop" ends the build process only; without this its helper processes would wait for ever."""
    parent = multiprocessing.parent_process()
    if parent is None:
        return
    threading.Thread(target=lambda: (parent.join(), os._exit(1)), daemon=True).start()


def _start(initializer, initargs):
    _end_with_parent()
    # the point comparisons take temporary memory by the gigabyte when they may; several processes must not
    os.environ['FACEFORGE_MEMORY_LIMIT_GB'] = '0.25'
    if initializer:
        initializer(*initargs)


def _chunk(function, jobs):
    return [function(job) for job in jobs]


def ordered(function, jobs, number, initializer=None, initargs=()):
    """function(job) for every job, in order, computed ahead on `number` processes.  Closing the generator drops what
    has not started.  Ends early when processes cannot be used: the caller does the rest itself."""
    pool = None
    try:
        pool = ProcessPoolExecutor(max_workers=number, initializer=_start, initargs=(initializer, initargs))
        ahead = []
        for job in jobs:
            ahead.append(pool.submit(function, job))
            if len(ahead) >= 2 * number:
                yield ahead.pop(0).result()
        while ahead:
            yield ahead.pop(0).result()
    except (BrokenProcessPool, OSError, RuntimeError):
        return
    finally:
        if pool is not None:
            pool.shutdown(wait=False, cancel_futures=True)


def run(function, jobs, number, initializer=None, initargs=(), progress=None, cancelled=lambda: False, chunk=CHUNK):
    """[function(job)] in the order of `jobs`; None where nothing was done (cancelled or no processes available).
    `function` and `initializer` have to be module-level functions."""
    results = [None] * len(jobs)
    pool = None
    try:
        pool = ProcessPoolExecutor(max_workers=number, initializer=_start, initargs=(initializer, initargs))
        waiting = {pool.submit(_chunk, function, jobs[start:start + chunk]): start
                   for start in range(0, len(jobs), chunk)}
        done = 0
        while waiting and not cancelled():
            finished, _ = wait(waiting, timeout=0.2, return_when=FIRST_COMPLETED)
            for future in finished:
                start = waiting.pop(future)
                part = future.result()
                results[start:start + len(part)] = part
                done += len(part)
            if finished and progress:
                progress(done, len(jobs))
    except (BrokenProcessPool, OSError, RuntimeError):
        pass                                    # the caller reads what is still missing
    finally:
        if pool is not None:
            pool.shutdown(wait=True, cancel_futures=True)
    return results
