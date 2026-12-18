"""Command line:

    python -m pesfmt info    <face.fpk | model.fmdl>
    python -m pesfmt obj     <face.fpk> <output folder>      (one OBJ per model)
    python -m pesfmt preview <face.fpk> <picture.png>        (front + side view of face_high)
    python -m pesfmt check   <face.fpk> [...]                (byte-identical round trip)
"""
import os
import sys

from . import Fpk, Fmdl, FaceFpk, export_obj


def _models(path):
    if path.lower().endswith('.fmdl'):
        return {os.path.basename(path): Fmdl.read(path)}
    face = FaceFpk.read(path)
    return {n: face.model(n) for n in face.model_names()}


def main(argv):
    if len(argv) < 2:
        print(__doc__); return 2
    cmd, args = argv[0], argv[1:]
    if cmd == 'info':
        fpk = Fpk.read(args[0]) if not args[0].lower().endswith('.fmdl') else None
        if fpk:
            print('files:', ', '.join(f'{f.name} ({len(f.data)} bytes)' for f in fpk.files))
        for name, m in _models(args[0]).items():
            print('\n' + name)
            print(m.summary())
            for p in m.texture_paths():
                print('   texture', p)
    elif cmd == 'obj':
        os.makedirs(args[1], exist_ok=True)
        for name, m in _models(args[0]).items():
            out = os.path.join(args[1], os.path.splitext(name)[0] + '.obj')
            export_obj(m, out)
            print('written', out)
    elif cmd == 'preview':
        from PIL import Image
        from .preview import render
        m = _models(args[0])['face_high.fmdl']
        a, b = render(m), render(m, yaw_deg=90)
        img = Image.new('RGB', (a.width * 2, a.height))
        img.paste(a, (0, 0)); img.paste(b, (a.width, 0))
        img.save(args[1]); print('written', args[1])
    elif cmd == 'check':
        bad = 0
        for p in args:
            raw = open(p, 'rb').read()
            face = FaceFpk.from_bytes(raw)
            for n in face.model_names():
                face.model(n)
            ok = face.to_bytes() == raw
            bad += not ok
            print('ok  ' if ok else 'DIFF', p)
        return 1 if bad else 0
    else:
        print(__doc__); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
