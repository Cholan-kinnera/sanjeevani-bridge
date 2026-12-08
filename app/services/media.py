"""Upload checks: verify real file type from bytes (not the client's claim), cap size,
and shrink photos before they go to Gemini. Re-encoding also strips EXIF (location) data."""

import io
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_PIXELS = 40_000_000  # refuse decompression bombs before decoding


class MediaError(ValueError):
    """An upload was rejected; the message is safe to show the user."""


@dataclass(frozen=True)
class Media:
    data: bytes
    mime_type: str


def prepare_image(raw: bytes, max_bytes: int, max_side: int) -> Media:
    if len(raw) > max_bytes:
        raise MediaError(f"Photo is too large (limit {max_bytes // 1_048_576} MB).")
    try:
        with Image.open(io.BytesIO(raw)) as img:
            if img.format not in ALLOWED_IMAGE_FORMATS:
                raise MediaError("Photo must be JPEG, PNG or WebP.")
            if img.width * img.height > MAX_PIXELS:
                raise MediaError("Photo resolution is too high.")
            rgb = ImageOps.exif_transpose(img).convert("RGB")
            rgb.thumbnail((max_side, max_side))
            out = io.BytesIO()
            rgb.save(out, format="JPEG", quality=80, optimize=True)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise MediaError("Could not read the photo.") from exc
    return Media(out.getvalue(), "image/jpeg")


def prepare_audio(raw: bytes, max_bytes: int) -> Media:
    """Accept only WAV, which the in-browser recorder produces."""
    if len(raw) > max_bytes:
        raise MediaError(f"Voice note is too long (limit {max_bytes // 1_048_576} MB).")
    if len(raw) < 44 or raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise MediaError("Voice note must be a WAV recording.")
    return Media(raw, "audio/wav")
