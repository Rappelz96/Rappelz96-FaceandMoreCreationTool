"""CLIP ViT-B/32 (MIT, quantized ONNX by Xenova) for pictures and short English texts, run locally with onnxruntime.
Files live in cache/models/clip (not shipped).  Used to compare hairstyles by look and by words ("short curly hair")."""
import json
import os
import re

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(ROOT, 'cache', 'models', 'clip')
MEAN = np.array([0.48145466, 0.4578275, 0.40821073], np.float32)
STD = np.array([0.26862954, 0.26130258, 0.27577711], np.float32)
START, END = 49406, 49407
PATTERN = re.compile(r"'s|'t|'re|'ve|'m|'ll|'d|[a-z]+|[0-9]|[^\sa-z0-9]+")
_state = {}

# the hair descriptors used as a "text profile" of a hairstyle
PROMPTS = ('short hair', 'medium length hair', 'long hair', 'a shaved head', 'a buzz cut', 'curly hair', 'wavy hair',
           'straight hair', 'afro hair', 'braided hair', 'dreadlocks', 'a ponytail', 'a man bun', 'slicked back hair',
           'hair with a side parting', 'a fade haircut', 'an undercut', 'a quiff', 'messy hair', 'voluminous hair',
           'thin hair', 'a receding hairline', 'a bald head', 'bangs on the forehead')


def available():
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return False
    return all(os.path.isfile(os.path.join(FOLDER, n)) for n in
               ('vision_model_quantized.onnx', 'text_model_quantized.onnx', 'vocab.json', 'merges.txt'))


def _session(name):
    if name not in _state:
        import onnxruntime as ort
        _state[name] = ort.InferenceSession(os.path.join(FOLDER, name + '_model_quantized.onnx'),
                                            providers=['CPUExecutionProvider'])
    return _state[name]


def _bytes_to_unicode():
    keep = list(range(ord('!'), ord('~') + 1)) + list(range(0xA1, 0xAD)) + list(range(0xAE, 0x100))
    chars, extra = keep[:], 0
    for b in range(256):
        if b not in keep:
            keep.append(b)
            chars.append(256 + extra)
            extra += 1
    return dict(zip(keep, map(chr, chars)))


def _tables():
    if 'vocab' not in _state:
        with open(os.path.join(FOLDER, 'vocab.json'), encoding='utf-8') as handle:
            _state['vocab'] = json.load(handle)
        with open(os.path.join(FOLDER, 'merges.txt'), encoding='utf-8') as handle:
            lines = handle.read().split('\n')[1:]
        _state['ranks'] = {tuple(line.split()): i for i, line in enumerate(l for l in lines if l.strip())}
        _state['bytes'] = _bytes_to_unicode()
    return _state['vocab'], _state['ranks'], _state['bytes']


def _bpe(token, ranks):
    word = tuple(token[:-1]) + (token[-1] + '</w>',)
    while len(word) > 1:
        pairs = {(a, b) for a, b in zip(word, word[1:])}
        best = min(pairs, key=lambda p: ranks.get(p, 1e9))
        if best not in ranks:
            break
        merged, i = [], 0
        while i < len(word):
            if i < len(word) - 1 and (word[i], word[i + 1]) == best:
                merged.append(word[i] + word[i + 1])
                i += 2
            else:
                merged.append(word[i])
                i += 1
        word = tuple(merged)
    return word


def tokenize(text):
    """[start, ..., end] token ids of an English text (lower-cased, at most 75 tokens)."""
    vocab, ranks, to_unicode = _tables()
    ids = []
    for piece in PATTERN.findall(' '.join(str(text).lower().split())):
        mapped = ''.join(to_unicode[b] for b in piece.encode('utf-8'))
        ids.extend(vocab[t] for t in _bpe(mapped, ranks))
    return [START] + ids[:75] + [END]


def text_vector(text):
    out = _session('text').run(None, {'input_ids': np.array([tokenize(text)], np.int64)})[0][0].astype(np.float64)
    return out / (np.linalg.norm(out) + 1e-12)


def image_vector(image):
    """Unit vector of a PIL image: shortest side to 224 (bicubic), centre crop."""
    image = image.convert('RGB')
    scale = 224 / min(image.size)
    image = image.resize((max(224, round(image.width * scale)), max(224, round(image.height * scale))), Image.BICUBIC)
    left, top = (image.width - 224) // 2, (image.height - 224) // 2
    x = (np.asarray(image.crop((left, top, left + 224, top + 224)), np.float32) / 255.0 - MEAN) / STD
    out = _session('vision').run(None, {'pixel_values': x.transpose(2, 0, 1)[None]})[0][0].astype(np.float64)
    return out / (np.linalg.norm(out) + 1e-12)


def profile(image_vec):
    """Similarity of a picture to each hair descriptor (centred, so common ground drops out)."""
    texts = _state.get('prompt_vectors')
    if texts is None:
        texts = _state['prompt_vectors'] = np.stack([text_vector('a photo of a man with ' + p) for p in PROMPTS])
    s = texts @ image_vec
    s = s - s.mean()
    return s / (np.linalg.norm(s) + 1e-12)
