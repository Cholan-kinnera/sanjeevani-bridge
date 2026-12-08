"""Orchestrates one request: model extraction, red-flag rules, then the action card.

If Gemini fails, the rules still run on the user's own text and the card says what
could not be processed.
"""

from typing import Protocol

from app.domain import red_flags
from app.domain.actions import build_card
from app.schemas import ActionCard, Extraction, Source
from app.services.gemini import GeminiError
from app.services.media import Media


class Extractor(Protocol):
    async def extract(self, text: str, image: Media | None, audio: Media | None) -> Extraction: ...


def texts_by_source(text: str, extraction: Extraction | None) -> dict[Source, str]:
    """Group the user's raw text and every extracted fact by the input it came from."""
    texts: dict[Source, list[str]] = {Source.TEXT: [text]}
    if extraction is not None:
        groups = (
            extraction.patient,
            extraction.symptoms,
            extraction.conditions,
            extraction.medicines,
            extraction.allergies,
            extraction.timeline,
        )
        for fact in (f for group in groups for f in group):
            texts.setdefault(fact.source, []).append(fact.value)
    return {source: "\n".join(parts) for source, parts in texts.items()}


async def triage(
    extractor: Extractor, text: str, image: Media | None, audio: Media | None
) -> ActionCard:
    extraction: Extraction | None = None
    warnings: list[str] = []
    try:
        extraction = await extractor.extract(text, image, audio)
    except GeminiError:
        sent = [name for name, media in (("photo", image), ("voice note", audio)) if media]
        warnings.append(
            "The AI assistant is unavailable, so only built-in safety rules checked your text."
            + (f" Not processed: {', '.join(sent)}." if sent else "")
        )
    if extraction and extraction.unreadable_inputs:
        names = ", ".join(s.value for s in extraction.unreadable_inputs)
        warnings.append(f"Could not read: {names}. Please describe it in words.")

    hits = red_flags.evaluate(texts_by_source(text, extraction))
    return build_card(red_flags.urgency_floor(hits), hits, extraction, warnings)
