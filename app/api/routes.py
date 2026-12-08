"""HTTP endpoints. Thin: validate input, delegate to services, map errors."""

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.security import RateLimiter
from app.config import get_settings
from app.samples import SAMPLES
from app.schemas import ActionCard
from app.services.gemini import GeminiExtractor
from app.services.media import Media, MediaError, prepare_audio, prepare_image
from app.services.triage import Extractor, triage

router = APIRouter(prefix="/api")
rate_limit = RateLimiter(get_settings().rate_limit_per_minute)


@lru_cache
def get_extractor() -> Extractor:
    return GeminiExtractor(get_settings())


async def _read_capped(upload: UploadFile | None, limit: int) -> bytes | None:
    """Read at most limit+1 bytes so oversized files are refused without buffering them."""
    if upload is None:
        return None
    data = await upload.read(limit + 1)
    return data or None


@router.post("/triage", dependencies=[Depends(rate_limit)])
async def triage_endpoint(
    extractor: Annotated[Extractor, Depends(get_extractor)],
    text: Annotated[str, Form()] = "",
    photo: Annotated[UploadFile | None, File()] = None,
    voice: Annotated[UploadFile | None, File()] = None,
) -> ActionCard:
    settings = get_settings()
    text = text.strip()
    if len(text) > settings.max_text_chars:
        raise HTTPException(413, f"Text is too long (limit {settings.max_text_chars} characters).")
    raw_image = await _read_capped(photo, settings.max_image_bytes)
    raw_audio = await _read_capped(voice, settings.max_audio_bytes)
    if not (text or raw_image or raw_audio):
        raise HTTPException(422, "Type what is happening, record a voice note, or add a photo.")
    try:
        image: Media | None = (
            prepare_image(raw_image, settings.max_image_bytes, settings.image_max_side_px)
            if raw_image
            else None
        )
        audio = prepare_audio(raw_audio, settings.max_audio_bytes) if raw_audio else None
    except MediaError as exc:
        raise HTTPException(422, str(exc)) from exc
    return await triage(extractor, text, image, audio)


@router.get("/samples")
async def samples() -> list[dict[str, str]]:
    return SAMPLES
