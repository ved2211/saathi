from app.routers.tts import _format_rate, _format_pitch, NEURAL_VOICES, DEFAULT_NEURAL_VOICE


def test_tts_rate_and_pitch_formatting():
    assert _format_rate(1.0) == "+0%"
    assert _format_rate(1.2) == "+20%"
    assert _format_rate(0.8) == "-20%"
    assert _format_pitch(1.0) == "+0Hz"
    assert _format_pitch(1.2) == "+10Hz"
    assert _format_pitch(0.8) == "-10Hz"


def test_list_neural_voices_endpoint(client):
    response = client.get("/api/tts/voices")
    assert response.status_code == 200
    data = response.json()
    assert "voices" in data
    assert len(data["voices"]) == len(NEURAL_VOICES)
    assert any(v["id"] == DEFAULT_NEURAL_VOICE for v in data["voices"])


def test_tts_empty_text_validation(client):
    response = client.post("/api/tts", json={"text": ""})
    assert response.status_code == 422
