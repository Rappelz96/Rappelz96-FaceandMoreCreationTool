"""Embedded flag pictures for languages whose PNG is not shipped as a separate file.

The bytes are 36x24 PNG files, base64 encoded so the source stays plain text.
"""
import base64

EMBEDDED = {
    'zh': (
        'iVBORw0KGgoAAAANSUhEUgAAACQAAAAYCAIAAAAd2sgZAAAAcElEQVR4nGO8pynAgBcobv1w35uAGiIBE1bT0djIIlS2DBlQy08QwAgPRkznI9sEkaXQboTP0Ayirp/QLaMDwGIZLfyE3TLa2YRuGdwmzKRBFcCIP1PDbaKKjwcon9EBDHTSH7Vs1LJRy0YtG4yWAQDnESFxGVsNQgAAAABJRU5ErkJggg=='
    ),
}


def data(code):
    """Base64 PNG data of the embedded flag of code, or None."""
    return EMBEDDED.get(code)


def image_bytes(code):
    text = EMBEDDED.get(code)
    return base64.b64decode(text) if text else None
