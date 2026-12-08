# Sanjeevani Bridge

Turns a panicked description, voice note or prescription photo (in English, Hindi or Hinglish) into a clear emergency action card and a handover for the doctor.

- **One Gemini call** pulls structured facts out of text, voice and photo, and checks them against a strict schema.
- **Deterministic red-flag rules** (`app/domain/red_flags.py`) set a minimum urgency that the model can never lower. Each rule cites Indian/WHO first-aid guidance.
- **Works without the AI:** if Gemini fails, the rules still check the user's text and the card says what wasn't processed.
- **Hardened:** prompt-injection wrapping, file types checked from the bytes, photo EXIF removed, upload size caps, CSP and security headers, per-IP rate limit.

> First-aid guidance only, not a diagnosis. In an emergency in India, call **112**.

## Run locally

```bash
cp .env.example .env          # add your GEMINI_API_KEY
uv sync
uv run uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000.

## Check

```bash
uv run ruff check . && uv run mypy app && uv run pytest
```

## Deploy (Cloud Run)

```bash
gcloud run deploy sanjeevani-bridge --source . --set-secrets GEMINI_API_KEY=gemini-key:latest
```
