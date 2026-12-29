"""AI endpoints — the Sarvam products, behind the backend.

* POST /api/ai/parse       Sarvam-105B (or the offline parser) turns a sentence into expenses
* POST /api/ai/transcribe  Saaras v4 voice to text (English / Telugu)
* POST /api/ai/explain     Sarvam-105B rephrases a calculated insight (numbers stay Python's)
* POST /api/ai/translate   Mayura translates text (Telugu interface), cached in SQLite
* POST /api/ai/speak       Bulbul reads text aloud (MP3)
"""

from __future__ import annotations

import hashlib
import re
import sqlite3

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile

from ..config import get_settings
from ..database.db import get_db
from ..schemas.ai import (
    ExplainRequest,
    ExplainResponse,
    ParseRequest,
    ParseResponse,
    SpeakRequest,
    TranscribeResponse,
    TranslateRequest,
    TranslateResponse,
)
from ..schemas.transaction import utc_now_iso
from ..services.ai_parser import parse_local, parse_with_sarvam
from ..services.sarvam import (
    SarvamError,
    chat_completion,
    text_to_speech,
    transcribe_audio,
    translate_text,
)

router = APIRouter(prefix="/api/ai", tags=["ai"])

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB - a 30 s clip is far smaller

# Language codes accepted by Saaras v4 for speech-to-text; "unknown" auto-detects.
ALLOWED_LANGUAGE_CODES = {
    "unknown", "en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN",
    "od-IN", "pa-IN", "ta-IN", "te-IN", "as-IN", "ur-IN", "ne-IN", "kok-IN",
    "ks-IN", "sd-IN", "sa-IN", "sat-IN", "mni-IN", "brx-IN", "mai-IN", "doi-IN",
}

# Audio content types Saaras accepts (exact values from its 400 message).
ALLOWED_AUDIO_TYPES = {
    "audio/mpeg", "audio/mp3", "audio/mpeg3", "audio/x-mpeg-3", "audio/x-mp3",
    "audio/wav", "audio/x-wav", "audio/wave", "audio/pcm_s16le", "audio/l16",
    "audio/raw", "application/octet-stream", "audio/aac", "audio/x-aac",
    "audio/aiff", "audio/x-aiff", "audio/ogg", "audio/opus", "audio/flac",
    "audio/x-flac", "audio/mp4", "audio/x-m4a", "audio/amr", "audio/x-ms-wma",
    "audio/webm", "video/webm",
}


def _normalise_audio_type(content_type: str | None) -> str:
    """Browsers send "audio/webm;codecs=opus"; Sarvam only accepts "audio/webm".
    Strip the parameters (and any quotes) and fall back to webm."""
    base = (content_type or "").split(";")[0].strip().strip('"').lower()
    return base if base in ALLOWED_AUDIO_TYPES else "audio/webm"


EXPLAIN_SYSTEM_PROMPT = (
    "You are Budget Buddy, a calm money-awareness companion for students. "
    "Rewrite the insight you are given as ONE or TWO short sentences in plain, warm language. "
    "Rules: use only the numbers that appear in the facts - never add, round or invent a number; "
    "do not give investment advice; no markdown, no bullets, no emojis. "
    "Reply in {language}."
)

_NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
_SMALL_NUMBERS = {str(n) for n in range(0, 11)}


def _numbers_in(text: str) -> set[str]:
    """Every number in the text, normalised so 180.0 and 180 count as the same."""
    out: set[str] = set()
    for match in _NUMBER_RE.findall(text):
        raw = match.replace(",", "").rstrip(".")
        try:
            number = float(raw)
            out.add(str(int(number)) if number.is_integer() else str(number))
        except ValueError:
            out.add(raw)
    return out


# --------------------------------------------------------------------------- #
# Parse — Sarvam-105B or the offline rule parser
# --------------------------------------------------------------------------- #

@router.post("/parse", response_model=ParseResponse)
def parse_expenses(payload: ParseRequest, conn: sqlite3.Connection = Depends(get_db)):
    """Turn a sentence like "I spent ₹50 on breakfast" into structured items.

    With a Sarvam API key set and provider="auto", Sarvam-105B does the
    extraction. Without a key (or with provider="local"), the built-in offline
    rule parser is used. Either way the user confirms before anything is saved.
    """
    settings = get_settings()
    categories = [
        r["name"] for r in conn.execute("SELECT name FROM categories ORDER BY sort_order")
    ]

    if payload.provider == "local" or not settings.sarvam_configured:
        items, unclear = parse_local(payload.text)
        notice = None
        if payload.provider == "auto":
            notice = "Using the built-in offline parser (SARVAM_API_KEY is not set on the backend)."
        return ParseResponse(
            items=items, unclear=unclear, source="local-rules", model=None, notice=notice
        )

    try:
        items, unclear = parse_with_sarvam(payload.text, settings, categories)
    except SarvamError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    return ParseResponse(
        items=items, unclear=unclear, source="sarvam", model=settings.sarvam_chat_model
    )


# --------------------------------------------------------------------------- #
# Transcribe — Saaras v4
# --------------------------------------------------------------------------- #

@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(
    file: UploadFile = File(...),
    language_code: str = Form(default="unknown"),
):
    """Transcribe a short voice recording (<= 30 s) with Sarvam Saaras v4.

    `language_code` picks the spoken language: "en-IN" for English, "te-IN" for
    Telugu, or "unknown" to auto-detect.
    """
    if language_code not in ALLOWED_LANGUAGE_CODES:
        raise HTTPException(status_code=422, detail=f"Unsupported language_code '{language_code}'.")

    settings = get_settings()
    if not settings.sarvam_configured:
        raise HTTPException(
            status_code=503,
            detail=(
                "Voice transcription needs a Sarvam API key. Add SARVAM_API_KEY to "
                "backend/.env, restart the backend, then try again. Text entry works "
                "without a key."
            ),
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="The recording is empty. Try recording again.")
    if len(content) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="The recording is too large (max 10 MB).")

    try:
        result = transcribe_audio(
            settings, file.filename, content, _normalise_audio_type(file.content_type), language_code
        )
    except SarvamError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    transcript = (result["transcript"] or "").strip()
    if not transcript:
        raise HTTPException(
            status_code=422,
            detail="No speech was detected in the recording. Try again a little closer to the mic.",
        )
    return TranscribeResponse(
        transcript=transcript, language_code=result.get("language_code"), model=settings.sarvam_stt_model
    )


# --------------------------------------------------------------------------- #
# Explain — Sarvam-105B rephrases an insight; the numbers stay Python's
# --------------------------------------------------------------------------- #

@router.post("/explain", response_model=ExplainResponse)
def explain_insight(payload: ExplainRequest):
    """Give an insight friendlier wording with Sarvam-105B.

    The model sees only the calculated facts. If its reply mentions a number that
    is not in those facts, the reply is rejected and the calculated wording is
    returned instead - so an AI sentence can never invent a figure.
    """
    settings = get_settings()
    template = payload.detail.strip()

    if not settings.sarvam_configured:
        return ExplainResponse(
            explanation=template,
            source="template",
            model=None,
            notice=(
                "Sarvam AI is not connected — showing the calculated explanation. "
                "Add SARVAM_API_KEY to let Sarvam-105B phrase it."
            ),
        )

    lines = [f"Title: {payload.title}", f"Detail: {payload.detail}"]
    if payload.why_it_matters:
        lines.append(f"Why it matters: {payload.why_it_matters}")
    if payload.metric:
        lines.append("Facts: " + "; ".join(f"{key} = {value}" for key, value in payload.metric.items()))
    facts = "\n".join(lines)

    language_name = "Telugu (te-IN)" if payload.language == "te-IN" else "English (en-IN)"
    system = EXPLAIN_SYSTEM_PROMPT.format(language=language_name)

    try:
        reply = chat_completion(
            settings,
            [{"role": "system", "content": system}, {"role": "user", "content": facts}],
            max_tokens=300,
        )
    except SarvamError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    reply = " ".join(reply.split())
    if not reply:
        return ExplainResponse(
            explanation=template,
            source="template",
            model=None,
            notice="Sarvam returned an empty reply — showing the calculated explanation.",
        )

    allowed = _numbers_in(facts) | _SMALL_NUMBERS
    if not (_numbers_in(reply) <= allowed):
        return ExplainResponse(
            explanation=template,
            source="template",
            model=settings.sarvam_chat_model,
            notice=(
                "Sarvam's reply mentioned a number that is not in your records, so the "
                "calculated wording is shown instead."
            ),
        )

    return ExplainResponse(
        explanation=reply, source="sarvam", model=settings.sarvam_chat_model, notice=None
    )


# --------------------------------------------------------------------------- #
# Translate — Mayura, cached in the translations table
# --------------------------------------------------------------------------- #

def _translation_key(lang: str, text: str) -> str:
    return hashlib.sha1(f"{lang}|{text}".encode("utf-8")).hexdigest()


@router.post("/translate", response_model=TranslateResponse)
def translate(payload: TranslateRequest, conn: sqlite3.Connection = Depends(get_db)):
    """Translate a batch of short texts with Mayura (default: English → Telugu).

    Results are cached in SQLite, so the same sentence is only sent to Mayura once.
    Without a Sarvam key the texts come back unchanged with `source: "unavailable"`
    and a notice — the UI stays in English instead of failing.
    """
    texts = list(payload.texts)

    if payload.target_language == "en-IN":
        return TranslateResponse(translations=texts, source="passthrough", model=None)

    settings = get_settings()
    if not settings.sarvam_configured:
        return TranslateResponse(
            translations=texts,
            source="unavailable",
            model=None,
            notice=(
                "Telugu translation needs a Sarvam API key (Mayura). Showing English for now — "
                "add SARVAM_API_KEY to the backend to switch it on."
            ),
        )

    translations: list[str] = []
    for text in texts:
        if not text:
            translations.append(text)
            continue
        key = _translation_key(payload.target_language, text)
        row = conn.execute(
            "SELECT translated_text FROM translations WHERE cache_key = ?", (key,)
        ).fetchone()
        if row is not None:
            translations.append(row["translated_text"])
            continue
        try:
            translated = translate_text(settings, text, payload.target_language)
        except SarvamError as exc:
            raise HTTPException(status_code=502, detail=str(exc))
        conn.execute(
            """
            INSERT OR REPLACE INTO translations (cache_key, lang, source_text, translated_text, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (key, payload.target_language, text, translated, utc_now_iso()),
        )
        translations.append(translated)

    return TranslateResponse(
        translations=translations, source="mayura", model=settings.sarvam_translate_model
    )


# --------------------------------------------------------------------------- #
# Speak — Bulbul text to speech (MP3)
# --------------------------------------------------------------------------- #

@router.post("/speak")
def speak(payload: SpeakRequest):
    """Return MP3 audio for the text, read by Bulbul in the chosen language."""
    settings = get_settings()
    if not settings.sarvam_configured:
        raise HTTPException(
            status_code=503,
            detail=(
                "Read-aloud needs a Sarvam API key (Bulbul). Add SARVAM_API_KEY to "
                "backend/.env, restart the backend, then try again."
            ),
        )
    try:
        audio = text_to_speech(settings, payload.text, payload.language_code)
    except SarvamError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    if not audio:
        raise HTTPException(status_code=502, detail="Sarvam returned no audio for that text.")
    return Response(content=audio, media_type="audio/mpeg")
