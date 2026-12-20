"""Choices of the main window that are stored under a language-independent key: hair colours, beard choice, base head.

Moved here from FaceForge.pyw in 0.60 without any change of behaviour."""
from .language import lang_text
from .texts import LANGS, T


# hair colours: key (photo2face --hair-colour), German, English; '' = from the photo
COLOURS = [('', 'aus dem Foto', 'from the photo'), ('schwarz', 'schwarz', 'black'),
           ('dunkelbraun', 'dunkelbraun', 'dark brown'), ('braun', 'braun', 'brown'),
           ('hellbraun', 'hellbraun', 'light brown'), ('dunkelblond', 'dunkelblond', 'dark blond'),
           ('blond', 'blond', 'blond'), ('hellblond', 'hellblond', 'light blond'), ('rot', 'rot', 'red'),
           ('grau', 'grau', 'grey')]


BEARDS = [('auto', 'automatisch', 'automatic'), ('no', 'ohne', 'without'), ('yes', 'mit', 'with')]


def beard_labels(lang):
    return [b[1] if lang == 'de' else (lang_text(lang, b[0], {b[0]: (b[1], b[2])}, 'B.')) for b in BEARDS]


def beard_label(key, lang):
    return next((lab for b, lab in zip(BEARDS, beard_labels(lang)) if b[0] == key), beard_labels(lang)[0])


def beard_key(label):
    for lang, _ in LANGS:
        for b, lab in zip(BEARDS, beard_labels(lang)):
            if lab == label:
                return b[0]
    return 'auto'


def base_key(text):
    t = text.strip()
    labels = {'auto', *(lang_text(lang, 'base_auto', T).strip().casefold() for lang, _ in LANGS)}
    return 'auto' if t.casefold() in labels else t


def colour_labels(lang):
    return [c[1] if lang == 'de' else (lang_text(lang, c[0] or '_', {c[0] or '_': (c[1], c[2])}, 'C.')) for c in COLOURS]


def colour_label(key, lang):
    return next((lab for c, lab in zip(COLOURS, colour_labels(lang)) if c[0] == key), colour_labels(lang)[0])


def colour_key(label):
    for lang, _ in LANGS:
        for c, lab in zip(COLOURS, colour_labels(lang)):
            if lab == label:
                return c[0]
    return ''
