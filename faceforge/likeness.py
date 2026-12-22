"""A number for "how much does the built face look like the photo": DINOv2-small (Apache-2.0, local ONNX) on the
face area of both pictures.  Neither picture's colour decides: both are compared in grey, so skin tone and light
change little.  It measures overall look, not identity; use it to compare variants of the same person, not as a verdict."""
import numpy as np
from PIL import Image

from . import hair_embed

SIDES = hair_embed.SIDES
BROW = hair_embed.BROW


def face_crop(rgb, landmarks, size=224):
    """Eyebrows to chin, a little wider than the cheeks, as grey."""
    L = np.asarray(landmarks)[:, :2]
    width = float(np.linalg.norm(L[SIDES[0]] - L[SIDES[1]]))
    cx = float((L[SIDES[0], 0] + L[SIDES[1], 0]) / 2)
    top = float(L[list(BROW), 1].mean()) - 0.25 * width
    bottom = float(L[:, 1].max()) + 0.05 * width
    image = Image.fromarray(np.asarray(rgb, np.uint8)).convert('L').convert('RGB')
    return image.crop(tuple(int(round(v)) for v in (cx - 0.62 * width, top, cx + 0.62 * width, bottom))).resize(
        (size, size), Image.BICUBIC)


def vector(rgb, landmarks):
    return hair_embed.embed(face_crop(rgb, landmarks))


def likeness(photo_vector, face_vector):
    """Cosine similarity, 1 = identical look."""
    return float(np.dot(photo_vector, face_vector))


def available():
    return hair_embed.available()
