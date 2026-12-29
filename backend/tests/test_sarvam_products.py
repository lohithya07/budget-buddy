"""Sarvam product endpoints: explain (Sarvam-105B), translate (Mayura), speak (Bulbul).

Tests run without a Sarvam key (the graceful paths) and with a fake client
(monkeypatched) to exercise the success paths without any network call.
"""

from __future__ import annotations

import app.routes.ai as ai_routes


# --------------------------------------------------------------------------- #
# Health lists the four products
# --------------------------------------------------------------------------- #

def test_health_lists_sarvam_products(client):
    body = client.get("/api/health").json()
    ids = [p["id"] for p in body["products"]]
    assert ids == ["chat", "stt", "translate", "tts"]
    models = {p["id"]: p["model"] for p in body["products"]}
    assert models["chat"] == "sarvam-105b"
    assert models["stt"] == "saaras:v4"
    assert models["translate"] == "mayura:v1"
    assert models["tts"] == "bulbul:v3"
    assert body["ai"]["translate_model"] == "mayura:v1"
    assert body["ai"]["tts_model"] == "bulbul:v3"


# --------------------------------------------------------------------------- #
# Explain (Sarvam-105B)
# --------------------------------------------------------------------------- #

def test_explain_without_key_returns_calculated_wording(client):
    response = client.post(
        "/api/ai/explain",
        json={
            "title": "“Snacks” keeps coming back",
            "detail": "You recorded Snacks on 4 different days in December — 4 times, ₹180 in total.",
            "why_it_matters": "Small repeated expenses are easy to overlook.",
            "metric": {"days": 4, "total": 180.0},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "template"
    assert body["explanation"] == "You recorded Snacks on 4 different days in December — 4 times, ₹180 in total."
    assert "SARVAM_API_KEY" in body["notice"]


def test_explain_with_sarvam_returns_the_reply(client, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "sk-test")
    monkeypatch.setattr(
        ai_routes,
        "chat_completion",
        lambda settings, messages, max_tokens=1024: "You spent ₹180 on snacks across 4 days this month.",
    )
    body = client.post(
        "/api/ai/explain",
        json={
            "title": "“Snacks” keeps coming back",
            "detail": "You recorded Snacks on 4 different days — ₹180 in total.",
            "metric": {"days": 4, "total": 180.0},
        },
    ).json()
    assert body["source"] == "sarvam"
    assert body["model"] == "sarvam-105b"
    assert body["explanation"].startswith("You spent ₹180")
    assert body["notice"] is None


def test_explain_rejects_a_number_that_is_not_in_the_facts(client, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "sk-test")
    monkeypatch.setattr(
        ai_routes,
        "chat_completion",
        lambda settings, messages, max_tokens=1024: "You could save ₹999 by cutting snacks!",
    )
    detail = "You recorded Snacks on 4 different days — ₹180 in total."
    body = client.post(
        "/api/ai/explain",
        json={"title": "Snacks", "detail": detail, "metric": {"days": 4, "total": 180.0}},
    ).json()
    assert body["source"] == "template"
    assert body["explanation"] == detail
    assert "not in your records" in body["notice"]


def test_explain_sends_the_requested_language(client, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "sk-test")
    seen = {}

    def fake(settings, messages, max_tokens=1024):
        seen["system"] = messages[0]["content"]
        return "మీరు ఈ నెలలో 4 రోజుల్లో ₹180 స్నాక్స్ కి ఖర్చు పెట్టారు."

    monkeypatch.setattr(ai_routes, "chat_completion", fake)
    body = client.post(
        "/api/ai/explain",
        json={
            "title": "Snacks",
            "detail": "You recorded Snacks on 4 different days — ₹180 in total.",
            "metric": {"days": 4, "total": 180.0},
            "language": "te-IN",
        },
    ).json()
    assert "Telugu" in seen["system"]
    assert body["source"] == "sarvam"


def test_explain_validation(client):
    assert client.post("/api/ai/explain", json={"title": "x", "detail": ""}).status_code == 422
    assert client.post("/api/ai/explain", json={"detail": "x"}).status_code == 422
    assert (
        client.post("/api/ai/explain", json={"title": "x", "detail": "y", "language": "fr-FR"}).status_code
        == 422
    )


# --------------------------------------------------------------------------- #
# Translate (Mayura)
# --------------------------------------------------------------------------- #

def test_translate_without_key_returns_original_text_with_notice(client):
    body = client.post(
        "/api/ai/translate", json={"texts": ["Spent this week", "Where it went"], "target_language": "te-IN"}
    ).json()
    assert body["source"] == "unavailable"
    assert body["translations"] == ["Spent this week", "Where it went"]
    assert "Mayura" in body["notice"]


def test_translate_to_english_is_passthrough(client):
    body = client.post(
        "/api/ai/translate", json={"texts": ["Hello"], "target_language": "en-IN"}
    ).json()
    assert body["source"] == "passthrough"
    assert body["translations"] == ["Hello"]


def test_translate_uses_mayura_and_caches(client, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "sk-test")
    calls: list[str] = []

    def fake_translate(settings, text, target_language_code, source_language_code="en-IN"):
        calls.append(text)
        return f"TE:{text}"

    monkeypatch.setattr(ai_routes, "translate_text", fake_translate)

    first = client.post(
        "/api/ai/translate", json={"texts": ["Spent this week", "Where it went"], "target_language": "te-IN"}
    ).json()
    assert first["source"] == "mayura"
    assert first["model"] == "mayura:v1"
    assert first["translations"] == ["TE:Spent this week", "TE:Where it went"]

    second = client.post(
        "/api/ai/translate", json={"texts": ["Spent this week"], "target_language": "te-IN"}
    ).json()
    assert second["translations"] == ["TE:Spent this week"]
    assert calls == ["Spent this week", "Where it went"]  # cached: Mayura was not called again


def test_translate_validation(client):
    assert client.post("/api/ai/translate", json={"texts": []}).status_code == 422
    assert client.post("/api/ai/translate", json={"texts": ["x"], "target_language": "fr-FR"}).status_code == 422
    assert client.post("/api/ai/translate", json={"texts": ["x" * 1001]}).status_code == 422
    assert client.post("/api/ai/translate", json={"texts": ["x"] * 31}).status_code == 422


# --------------------------------------------------------------------------- #
# Speak (Bulbul)
# --------------------------------------------------------------------------- #

def test_speak_without_key_explains_what_is_missing(client):
    response = client.post("/api/ai/speak", json={"text": "This week you spent ₹1,270.", "language_code": "en-IN"})
    assert response.status_code == 503
    assert "SARVAM_API_KEY" in response.json()["detail"]


def test_speak_returns_mp3_with_bulbul(client, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "sk-test")
    monkeypatch.setattr(ai_routes, "text_to_speech", lambda settings, text, code: b"ID3fake-mp3-bytes")
    response = client.post(
        "/api/ai/speak", json={"text": "This week you spent ₹1,270.", "language_code": "te-IN"}
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/mpeg")
    assert response.content == b"ID3fake-mp3-bytes"


def test_speak_validation(client):
    assert client.post("/api/ai/speak", json={"text": "hi", "language_code": "fr-FR"}).status_code == 422
    assert client.post("/api/ai/speak", json={"text": "   "}).status_code == 422
    assert client.post("/api/ai/speak", json={"text": "x" * 2501}).status_code == 422


# --------------------------------------------------------------------------- #
# The number guard helper
# --------------------------------------------------------------------------- #

def test_numbers_in_normalises_formats():
    assert ai_routes._numbers_in("₹1,270 and 180.0 and 0.84 and 50%") == {"1270", "180", "0.84", "50"}
