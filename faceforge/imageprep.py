"""Conservative, non-generative photo cleanup for low-resolution face inputs.

Natural correction is deliberately identity-preserving: it changes lighting,
colour balance and local contrast, but does not synthesize facial features.
The original file is never modified.  ``enhance_photo`` remains the public
path-based API used by existing FaceForge workflows.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from .photocheck import open_source_image
from .landmarks import detect, FACE_OVAL


EYE_CONTOURS = (
    [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246],
    [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398],
)


def _face_landmarks(rgb):
    """Return landmarks if the optional runtime/model is available.

    Photo enhancement must remain usable without MediaPipe model files.  The
    face-building pipeline still reports its own model errors at the point
    where face geometry actually requires landmarks.
    """
    try:
        return detect(np.ascontiguousarray(rgb, dtype=np.uint8))
    except (ImportError, FileNotFoundError):
        return None


def _face_mask(shape, landmarks, cv2):
    if landmarks is None:
        return None
    h, w = shape
    mask = np.zeros((h, w), np.uint8)
    points = np.rint(landmarks[FACE_OVAL, :2]).astype(np.int32)
    cv2.fillPoly(mask, [points], 255)
    sigma = max(1.0, min(h, w) * 0.008)
    return cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (0, 0), sigma)


def _white_balance(rgb, strength, cv2):
    """Very mild gray-neutral balancing; never force skin itself to grey."""
    lab = cv2.cvtColor(np.ascontiguousarray(rgb), cv2.COLOR_RGB2LAB)
    a = lab[..., 1].astype(np.float32) - 128.0
    b = lab[..., 2].astype(np.float32) - 128.0
    luminance = lab[..., 0]
    chroma = np.hypot(a, b)
    neutral = (chroma < 20.0) & (luminance > 38) & (luminance < 238)
    if int(neutral.sum()) < max(80, int(rgb.shape[0] * rgb.shape[1] * 0.005)):
        return rgb, False
    samples = rgb[neutral].astype(np.float32)
    means = np.maximum(samples.mean(axis=0), 1.0)
    target = float(np.mean(means))
    gains = np.clip(target / means, 0.96, 1.04)
    gains = 1.0 + (gains - 1.0) * (0.45 * strength)
    result = np.clip(rgb.astype(np.float32) * gains[None, None, :], 0, 255).astype(np.uint8)
    return result, bool(np.max(np.abs(gains - 1.0)) > 1e-4)


def _exposure_and_shadows(rgb, strength, cv2, face_mask=None):
    """Adjust global exposure gently and lift broad local shadow fields.

    The correction is applied to LAB luminance only, preserving chroma and
    high-frequency facial detail.  When a face mask exists, the separate
    landmark-aware ``skinlight.delight`` handles that region.
    """
    lab = cv2.cvtColor(np.ascontiguousarray(rgb), cv2.COLOR_RGB2LAB).astype(np.float32)
    luminance = lab[..., 0]
    valid_mask = (luminance > 8) & (luminance < 248)
    valid = luminance[valid_mask]
    if valid.size < 64:
        return rgb, {'exposure_gamma': 1.0, 'shadow_lift': 0.0}

    median = float(np.median(valid))
    gamma = 1.0
    if median < 92.0:
        gamma = 1.0 - min(0.16, (92.0 - median) / 92.0 * 0.16 * strength)
    elif median > 190.0:
        gamma = 1.0 + min(0.10, (median - 190.0) / 65.0 * 0.10 * strength)
    if abs(gamma - 1.0) > 1e-4:
        x = np.clip(luminance / 255.0, 0, 1)
        luminance = np.power(x, gamma, dtype=np.float32) * 255.0

    sigma = max(2.0, min(rgb.shape[:2]) * 0.055)
    illumination = cv2.GaussianBlur(luminance, (0, 0), sigma)
    target = float(np.percentile(illumination[valid_mask], 68))
    shadow_field = np.clip((target - illumination - 7.0) / 58.0, 0.0, 1.0)
    if face_mask is not None:
        shadow_field *= (1.0 - np.clip(face_mask, 0.0, 1.0))
    lift = 15.0 * strength
    delta = shadow_field * lift
    luminance = np.clip(luminance + delta, 0.0, 255.0)
    lab[..., 0] = luminance
    corrected = cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2RGB)
    return corrected, {'exposure_gamma': round(float(gamma), 4),
                       'shadow_lift': round(float(delta.max()) if delta.size else 0.0, 2)}


def _eye_mask(shape, landmarks, cv2):
    eyes = np.zeros(shape, np.uint8)
    for contour in EYE_CONTOURS:
        cv2.fillPoly(eyes, [np.rint(landmarks[contour, :2]).astype(np.int32)], 255)
    width = float(np.ptp(landmarks[FACE_OVAL, 0]))
    soft = cv2.GaussianBlur(eyes.astype(np.float32) / 255.0, (0, 0), max(1.0, width * 0.02))
    return np.clip(soft * 2.0, 0.0, 1.0)


def _open_face_shadows(rgb, landmarks, face_mask, strength, cv2):
    """Lift shaded face areas; leave eyes, highlights and near-black detail alone."""
    lab = cv2.cvtColor(np.ascontiguousarray(rgb), cv2.COLOR_RGB2LAB).astype(np.float32)
    luminance = lab[..., 0]
    inside = face_mask > 0.5
    if int(inside.sum()) < 64:
        return rgb
    reference = float(np.percentile(luminance[inside], 75))
    width = float(np.ptp(landmarks[FACE_OVAL, 0]))
    local = cv2.GaussianBlur(luminance, (0, 0), max(1.0, width * 0.035))
    shade = np.clip((reference - local) / max(reference, 1.0), 0.0, 1.0)
    protect = _eye_mask(luminance.shape, landmarks, cv2)
    delta = 42.0 * strength * shade * np.clip(luminance / 35.0, 0.0, 1.0)
    lab[..., 0] = np.clip(luminance + delta * face_mask * (1.0 - protect), 0.0, 255.0)
    return cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2RGB)


def _natural_correct(rgb, landmarks, performance=None, strength=0.65):
    import cv2

    strength = float(np.clip(strength, 0.0, 1.0))
    if strength <= 0.0:
        return rgb.copy(), {'face_detected': landmarks is not None, 'white_balance': False,
                            'exposure_gamma': 1.0, 'shadow_lift': 0.0,
                            'face_shadow_correction': False, 'strength': strength}

    from .performance import photo_median
    filtered, backend = photo_median(np.ascontiguousarray(rgb), performance)
    # Median blending reduces isolated JPEG noise without washing out pores.
    result = np.asarray(Image.blend(Image.fromarray(rgb), Image.fromarray(filtered),
                                    0.10 * strength), dtype=np.uint8)

    result, white_balance = _white_balance(result, strength, cv2)
    face_mask = _face_mask(result.shape[:2], landmarks, cv2)
    result, light_info = _exposure_and_shadows(result, strength, cv2, face_mask)

    face_corrected = False
    if landmarks is not None:
        try:
            from .skinlight import delight
            face_result = delight(result, landmarks, mix=0.52 * strength)
            # Keep the transition at the face oval soft and do not touch hair or
            # the background.  The routine itself masks the oval; this blend is
            # an extra safety boundary for its output.
            if face_mask is not None:
                mix = np.clip(face_mask * (0.78 * strength), 0.0, 1.0)[..., None]
                result = np.clip(result.astype(np.float32) * (1.0 - mix) +
                                 face_result.astype(np.float32) * mix, 0, 255).astype(np.uint8)
            else:
                result = face_result
            face_corrected = True
        except (ImportError, FileNotFoundError, ValueError, RuntimeError):
            # General shadow correction above remains a valid fallback.
            face_corrected = False

    if face_mask is not None:
        result = _open_face_shadows(result, landmarks, face_mask, strength, cv2)

    # A restrained luminance contrast curve keeps the source's colour identity.
    result_image = Image.fromarray(result, 'RGB')
    result_image = ImageEnhance.Contrast(result_image).enhance(1.0 + 0.025 * strength)
    result_image = result_image.filter(ImageFilter.UnsharpMask(
        radius=1.0, percent=int(22 + 18 * strength), threshold=5))
    result = np.asarray(result_image, dtype=np.uint8)
    if face_mask is not None:
        # Keep the source eyes: lighting correction dulls the whites and catchlights.
        keep = _eye_mask(result.shape[:2], landmarks, cv2)[..., None]
        result = np.rint(result * (1.0 - keep) + rgb * keep).astype(np.uint8)
    metadata = {
        'face_detected': landmarks is not None,
        'white_balance': white_balance,
        'exposure_gamma': light_info['exposure_gamma'],
        'shadow_lift': light_info['shadow_lift'],
        'face_shadow_correction': face_corrected,
        'median_backend': backend,
        'strength': strength,
        'hair_segmentation': False,
        'ai_reconstruction': False,
    }
    return result, metadata


def enhance_image(image, performance=None, strength=0.65):
    """Return ``(enhanced_pillow_image, metadata)`` without writing any file.

    Alpha channels are retained.  The caller owns the returned image.
    """
    if not isinstance(image, Image.Image):
        raise TypeError('image must be a PIL.Image.Image')
    im = ImageOps.exif_transpose(image)
    has_alpha = (im.mode in ('RGBA', 'LA', 'PA') or
                 (im.mode == 'P' and 'transparency' in im.info))
    if has_alpha:
        rgba = im.convert('RGBA')
        rgb_image = rgba.convert('RGB')
        alpha = rgba.getchannel('A')
    else:
        rgb_image = im.convert('RGB')
        alpha = None

    rgb = np.asarray(rgb_image, dtype=np.uint8)
    landmarks = _face_landmarks(rgb)
    corrected, metadata = _natural_correct(rgb, landmarks, performance, strength)

    if landmarks is not None:
        face_h = float(np.linalg.norm(landmarks[152, :2] - landmarks[10, :2]))
        scale = min(2.5, max(1.0, 210.0 / max(face_h, 1.0)))
    else:
        scale = min(2.0, max(1.0, 300.0 / max(min(rgb_image.size), 1)))
    if scale > 1.01:
        size = (max(1, round(rgb_image.width * scale)),
                max(1, round(rgb_image.height * scale)))
        corrected_image = Image.fromarray(corrected, 'RGB').resize(size, Image.Resampling.LANCZOS)
        if alpha is not None:
            alpha = alpha.resize(size, Image.Resampling.LANCZOS)
    else:
        corrected_image = Image.fromarray(corrected, 'RGB')

    if alpha is not None:
        corrected_image.putalpha(alpha)
    return corrected_image, metadata


def save_enhanced_image(image, destination):
    """Atomically save a corrected copy as PNG; never alter the source path."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.faceforge-photo-', suffix='.png',
                                     dir=str(destination.parent))
    os.close(fd)
    try:
        image.save(temporary, format='PNG')
        os.replace(temporary, destination)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
    return str(destination)


def enhance_photo(src, dst, performance=None, strength=0.65):
    """Create an enhanced PNG copy.  ``src`` is always left untouched."""
    im = open_source_image(src)
    with im:
        enhanced, _metadata = enhance_image(im, performance, strength)
    return save_enhanced_image(enhanced, dst)
