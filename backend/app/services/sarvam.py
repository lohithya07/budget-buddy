"""Thin Sarvam AI client.

Four Sarvam products are used by the app:

* Sarvam-105B  — chat completions: parse expenses, explain insights
* Saaras v4    — speech to text (English + Telugu voice input)
* Mayura       — translation (Telugu interface text)
* Bulbul       — text to speech (read the weekly reflection aloud)
"""

from __future__ import annotations

import base64

import httpx

from ..config import Settings

CHAT_COMPLETIONS_PATH = "/v2/chat/completions"
SPEECH_TO_TEXT_PATH = "/speech-to-text"


class SarvamError(Exception):
    """A failure talking to Sarvam, with the provider's own status and message."""

    def __init__(self, status_code: int | None, message: str, code: str | None = None):
        self.status_code = status_code
        self.code = code
        self.message = message
        if status_code is not None:
            label = f"Sarvam API error ({status_code}{' ' + code if code else ''})"
        else:
            label = "Sarvam request failed"
        super().__init__(f"{label}: {message}")


def _raise_for_status(response: httpx.Response) -> None:
    message = None
    code = None
    try:
        body = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            message = error.get("message")
            code = error.get("code")
        elif isinstance(error, str):
            message = error
        message = message or body.get("detail") or body.get("message")
    message = message or response.text[:300] or "The request was rejected."
    raise SarvamError(response.status_code, str(message), code)


def chat_completion(settings: Settings, messages: list[dict], max_tokens: int = 1024) -> str:
    """Return the assistant message content from Sarvam-105B."""
    url = f"{settings.sarvam_base_url}{CHAT_COMPLETIONS_PATH}"
    payload = {
        "model": settings.sarvam_chat_model,
        "messages": messages,
        "max_tokens": max_tokens,
    }
    try:
        response = httpx.post(
            url,
            headers={"api-subscription-key": settings.sarvam_api_key},
            json=payload,
            timeout=settings.sarvam_timeout_seconds,
        )
    except httpx.TimeoutException:
        raise SarvamError(None, "The Sarvam API did not reply in time. Check your connection and try again.")
    except httpx.HTTPError as exc:
        raise SarvamError(None, f"Could not reach the Sarvam API ({exc}). Check your connection.")

    if response.status_code != 200:
        _raise_for_status(response)

    try:
        data = response.json()
        return data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError, ValueError):
        raise SarvamError(None, "The Sarvam API returned an unexpected response.")


def transcribe_audio(
    settings: Settings,
    filename: str | None,
    content: bytes,
    content_type: str | None,
    language_code: str = "unknown",
) -> dict:
    """Send a short recording (<= 30 s) to Saaras v4 and return the transcript."""
    url = f"{settings.sarvam_base_url}{SPEECH_TO_TEXT_PATH}"
    data = {"model": settings.sarvam_stt_model, "mode": "transcribe"}
    if language_code and language_code != "unknown":
        data["language_code"] = language_code
    files = {"file": (filename or "recording.webm", content, content_type or "audio/webm")}
    try:
        response = httpx.post(
            url,
            headers={"api-subscription-key": settings.sarvam_api_key},
            data=data,
            files=files,
            timeout=max(settings.sarvam_timeout_seconds, 60.0),
        )
    except httpx.TimeoutException:
        raise SarvamError(None, "The Sarvam API did not reply in time. Check your connection and try again.")
    except httpx.HTTPError as exc:
        raise SarvamError(None, f"Could not reach the Sarvam API ({exc}). Check your connection.")

    if response.status_code != 200:
        _raise_for_status(response)

    try:
        body = response.json()
    except ValueError:
        raise SarvamError(None, "The Sarvam API returned an unexpected response.")
    return {
        "transcript": body.get("transcript") or "",
        "language_code": body.get("language_code"),
    }


# --------------------------------------------------------------------------- #
# Mayura — translation (POST /translate)
# --------------------------------------------------------------------------- #

TRANSLATE_PATH = "/translate"
TEXT_TO_SPEECH_PATH = "/text-to-speech"

MAX_TRANSLATE_CHARS = 1000  # mayura:v1 limit per request


def _chunks(text: str, limit: int = MAX_TRANSLATE_CHARS) -> list[str]:
    """Split a long text at sentence/word boundaries so each chunk fits the API limit."""
    if len(text) <= limit:
        return [text]
    parts: list[str] = []
    remaining = text
    while len(remaining) > limit:
        window = remaining[:limit]
        cut = max(window.rfind(". "), window.rfind("! "), window.rfind("? "), window.rfind("\n"))
        if cut <= 0:
            cut = window.rfind(" ")
        if cut <= 0:
            cut = limit - 1
        parts.append(remaining[: cut + 1].strip())
        remaining = remaining[cut + 1 :].strip()
    if remaining:
        parts.append(remaining)
    return parts


def translate_text(
    settings: Settings,
    text: str,
    target_language_code: str,
    source_language_code: str = "en-IN",
) -> str:
    """Translate short text with Mayura (model from settings.sarvam_translate_model)."""
    url = f"{settings.sarvam_base_url}{TRANSLATE_PATH}"
    out: list[str] = []
    for chunk in _chunks(text.strip()):
        if not chunk:
            continue
        payload = {
            "input": chunk,
            "source_language_code": source_language_code,
            "target_language_code": target_language_code,
            "model": settings.sarvam_translate_model,
            "mode": "modern-colloquial",
            "numerals_format": "international",
        }
        try:
            response = httpx.post(
                url,
                headers={"api-subscription-key": settings.sarvam_api_key},
                json=payload,
                timeout=settings.sarvam_timeout_seconds,
            )
        except httpx.TimeoutException:
            raise SarvamError(None, "The Sarvam API did not reply in time. Check your connection and try again.")
        except httpx.HTTPError as exc:
            raise SarvamError(None, f"Could not reach the Sarvam API ({exc}). Check your connection.")

        if response.status_code != 200:
            _raise_for_status(response)

        try:
            body = response.json()
            out.append(body.get("translated_text") or chunk)
        except ValueError:
            raise SarvamError(None, "The Sarvam API returned an unexpected response.")
    return " ".join(part.strip() for part in out if part).strip() or text


# --------------------------------------------------------------------------- #
# Bulbul — text to speech (POST /text-to-speech)
# --------------------------------------------------------------------------- #

MAX_TTS_CHARS = 2500


def text_to_speech(settings: Settings, text: str, language_code: str) -> bytes:
    """Return MP3 audio for `text` (Bulbul). `audios` in the reply is base64."""
    url = f"{settings.sarvam_base_url}{TEXT_TO_SPEECH_PATH}"
    payload = {
        "text": text[:MAX_TTS_CHARS],
        "language_code": language_code,
        "model": settings.sarvam_tts_model,
        "output_audio_codec": "mp3",
        "enable_preprocessing": True,
    }
    if settings.sarvam_tts_speaker:
        payload["speaker"] = settings.sarvam_tts_speaker
    try:
        response = httpx.post(
            url,
            headers={"api-subscription-key": settings.sarvam_api_key},
            json=payload,
            timeout=max(settings.sarvam_timeout_seconds, 60.0),
        )
    except httpx.TimeoutException:
        raise SarvamError(None, "The Sarvam API did not reply in time. Check your connection and try again.")
    except httpx.HTTPError as exc:
        raise SarvamError(None, f"Could not reach the Sarvam API ({exc}). Check your connection.")

    if response.status_code != 200:
        _raise_for_status(response)

    try:
        body = response.json()
        audios = body.get("audios") or []
        return b"".join(base64.b64decode(chunk) for chunk in audios)
    except (ValueError, TypeError):
        raise SarvamError(None, "The Sarvam API returned an unexpected response.")
