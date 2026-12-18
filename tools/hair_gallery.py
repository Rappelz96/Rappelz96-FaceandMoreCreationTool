import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from photo2face import Head, SUGGESTED, _index, load_photo, pick_hair


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--id', required=True)
    parser.add_argument('--count', type=int, choices=(6, 24, 100), default=6)
    args = parser.parse_args()
    if not args.id.isdecimal():
        parser.error('Invalid player ID')
    metadata = args.out / (args.id + '_info.json')
    info = json.loads(metadata.read_text(encoding='utf-8'))
    head = Head(args.out / args.id)
    index = _index(info['base'], quiet=True)
    pick_hair(head, np.asarray(load_photo(info['photo'])), args.id, str(args.out),
              index, recolour=info.get('recolour', True), quiet=True, n=args.count,
              colour=info.get('hair_colour') or None, donor_beard=info.get('donor_beard', 'auto'),
              geometry_light=info.get('geometry_light', False), render_hair=True)
    dirs = SUGGESTED[args.id]
    info.update(suggestion_dirs=dirs, suggestions=[os.path.basename(d) for d in dirs])
    temporary = metadata.with_suffix('.tmp')
    temporary.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding='utf-8')
    temporary.replace(metadata)


if __name__ == '__main__':
    main()
