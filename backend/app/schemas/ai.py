"""Schemas for the AI endpoints (parse, transcribe, explain, translate, speak)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

Language = Literal["en-IN", "te-IN"]


class ParseRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    provider: Literal["auto", "local"] = "auto"

    @field_validator("text")
    @classmethod
    def _text(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Tell me what you spent first")
        return cleaned


class ParsedItem(BaseModel):
    description: str
    amount: float
    category: str


class UnclearItem(BaseModel):
    text: str
    reason: str


class ParseResponse(BaseModel):
    items: list[ParsedItem]
    unclear: list[UnclearItem]
    source: str  # "local-rules" or "sarvam"
    model: str | None = None
    notice: str | None = None


class TranscribeResponse(BaseModel):
    transcript: str
    language_code: str | None = None
    model: str


# --------------------------------------------------------------------------- #
# Explain (Sarvam-105B rephrases a calculated insight)
# --------------------------------------------------------------------------- #

class ExplainRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    detail: str = Field(min_length=1, max_length=700)
    why_it_matters: str | None = Field(default=None, max_length=400)
    metric: dict = Field(default_factory=dict)
    language: Language = "en-IN"


class ExplainResponse(BaseModel):
    explanation: str
    source: str  # "sarvam" | "template"
    model: str | None = None
    notice: str | None = None


# --------------------------------------------------------------------------- #
# Translate (Mayura)
# --------------------------------------------------------------------------- #

class TranslateRequest(BaseModel):
    texts: list[str] = Field(min_length=1, max_length=30)
    target_language: Language = "te-IN"

    @field_validator("texts")
    @classmethod
    def _texts(cls, values: list[str]) -> list[str]:
        cleaned = []
        for value in values:
            text = " ".join(str(value).split())
            if len(text) > 1000:
                raise ValueError("Each text must be 1000 characters or fewer")
            cleaned.append(text)
        return cleaned


class TranslateResponse(BaseModel):
    translations: list[str]
    source: str  # "mayura" | "passthrough" | "unavailable"
    model: str | None = None
    notice: str | None = None


# --------------------------------------------------------------------------- #
# Speak (Bulbul)
# --------------------------------------------------------------------------- #

class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    language_code: Language = "en-IN"

    @field_validator("text")
    @classmethod
    def _text(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Nothing to read out")
        return cleaned
