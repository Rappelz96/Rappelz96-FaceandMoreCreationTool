"""Tutorial files: choose the file for a language and split simple Markdown into blocks for display."""
import re
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / 'docs' / 'guide'
ZH_TUTORIAL = Path(__file__).resolve().parent.parent / 'docs' / 'zh' / 'TUTORIAL_zh.md'
FALLBACK = 'en'


def tutorial_path(lang, folder=FOLDER):
    """docs/guide/TUTORIAL_<lang>.md, else the English one, else None."""
    folder = Path(folder)
    choices = [folder / f'TUTORIAL_{lang}.md']
    if lang == 'zh':
        choices.append(ZH_TUTORIAL)
    choices.append(folder / f'TUTORIAL_{FALLBACK}.md')
    for path in choices:
        if path.is_file():
            return path
    return None


def clean_inline(text):
    """Links become their text; bold and code markers are kept for the viewer to style."""
    return re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)


def parse(markdown):
    """List of (kind, text): h1, h2, quote, item, row, text, rule, blank."""
    blocks = []
    for line in markdown.replace('\r\n', '\n').split('\n'):
        stripped = line.strip()
        if not stripped:
            blocks.append(('blank', ''))
        elif stripped.startswith('## '):
            blocks.append(('h2', clean_inline(stripped[3:])))
        elif stripped.startswith('# '):
            blocks.append(('h1', clean_inline(stripped[2:])))
        elif stripped.startswith('>'):
            blocks.append(('quote', clean_inline(stripped.lstrip('> ').strip())))
        elif stripped == '---':
            blocks.append(('rule', ''))
        elif stripped.startswith('|'):
            if set(stripped) <= set('|-: '):
                continue
            cells = [c.strip() for c in stripped.strip('|').split('|')]
            blocks.append(('row', '   ·   '.join(clean_inline(c) for c in cells)))
        elif re.match(r'^(\d+\.|[-*])\s', stripped):
            blocks.append(('item', clean_inline(stripped)))
        else:
            blocks.append(('text', clean_inline(stripped)))
    return blocks


def inline_spans(text):
    """Split text into (piece, style) with style in '', 'bold', 'code'."""
    spans = []
    for part in re.split(r'(\*\*[^*]+\*\*|`[^`]+`)', text):
        if part.startswith('**') and part.endswith('**') and len(part) > 4:
            spans.append((part[2:-2], 'bold'))
        elif part.startswith('`') and part.endswith('`') and len(part) > 2:
            spans.append((part[1:-1], 'code'))
        elif part:
            spans.append((part, ''))
    return spans
