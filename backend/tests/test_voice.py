"""Voice input language handling: English (en-IN) and Telugu (te-IN)."""

from __future__ import annotations


def test_parse_telugu_sentence(client):
    body = client.post(
        "/api/ai/parse",
        json={"text": "నేను టిఫిన్ కి ₹50, బస్ కి ₹30, స్నాక్స్ కి ₹60 ఖర్చు పెట్టాను."},
    ).json()
    assert body["source"] == "local-rules"
    assert [(i["description"], i["amount"], i["category"]) for i in body["items"]] == [
        ("టిఫిన్", 50.0, "Food"),
        ("బస్", 30.0, "Transport"),
        ("స్నాక్స్", 60.0, "Food"),
    ]
    assert body["unclear"] == []


def test_parse_telugu_with_rupees_suffix(client):
    body = client.post("/api/ai/parse", json={"text": "భోజనం కి 80 రూపాయలు"}).json()
    assert body["items"] == [{"description": "భోజనం", "amount": 80.0, "category": "Food"}]


def test_parse_mixed_english_and_telugu(client):
    body = client.post(
        "/api/ai/parse", json={"text": "Auto 40 మరియు tea 15"}
    ).json()
    assert [(i["description"], i["amount"], i["category"]) for i in body["items"]] == [
        ("Auto", 40.0, "Transport"),
        ("Tea", 15.0, "Food"),
    ]


def test_transcribe_accepts_english_and_telugu_codes(client):
    # No Sarvam key in tests, so a valid language reaches the "needs a key" check.
    for code in ("en-IN", "te-IN", "unknown"):
        response = client.post(
            "/api/ai/transcribe",
            files={"file": ("recording.webm", b"fake-audio", "audio/webm")},
            data={"language_code": code},
        )
        assert response.status_code == 503, (code, response.text)
        assert "SARVAM_API_KEY" in response.json()["detail"]


def test_transcribe_rejects_unsupported_language(client):
    response = client.post(
        "/api/ai/transcribe",
        files={"file": ("recording.webm", b"fake-audio", "audio/webm")},
        data={"language_code": "fr-FR"},
    )
    assert response.status_code == 422
    assert "language_code" in response.json()["detail"]


def test_transcribe_defaults_to_auto_detect(client):
    response = client.post(
        "/api/ai/transcribe",
        files={"file": ("recording.webm", b"fake-audio", "audio/webm")},
    )
    assert response.status_code == 503  # default language_code=unknown is accepted
