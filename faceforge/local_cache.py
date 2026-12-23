"""Small values remembered between program starts, one JSON file per name in the program's cache folder (never touched
by updates, safe to delete).  Reading or writing never raises."""
import json
import os
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / 'cache'
LIMIT = 200


def load(name):
    try:
        data = json.loads((FOLDER / (name + '.json')).read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def store(name, key, value):
    try:
        data = load(name)
        data.pop(key, None)
        data[key] = value
        for old in list(data)[:-LIMIT]:
            del data[old]
        FOLDER.mkdir(exist_ok=True)
        temporary = FOLDER / f'{name}.{os.getpid()}.tmp'
        temporary.write_text(json.dumps(data), encoding='utf-8')
        os.replace(temporary, FOLDER / (name + '.json'))
    except (OSError, TypeError, ValueError):
        pass
