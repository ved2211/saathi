from app.routers.sos import sanitize_phone_digits, build_sos_message


def test_sanitize_phone_digits():
    assert sanitize_phone_digits("+91 98765-43210") == "919876543210"


def test_build_sos_message_en_and_hi():
    en_msg = build_sos_message("Mom", "Chair near on your left", "https://maps.google.com/?q=28.613900,77.209000", lang="en")
    assert "SAATHI EMERGENCY ALERT" in en_msg
    assert "Mom" in en_msg
    assert "https://maps.google.com/?q=28.613900,77.209000" in en_msg

    hi_msg = build_sos_message("माँ", "सीधे सामने कुर्सी है", "https://maps.google.com/?q=28.613900,77.209000", lang="hi")
    assert "साथी आपातकालीन अलर्ट" in hi_msg
    assert "माँ" in hi_msg


def test_sos_endpoint_returns_whatsapp_link(client):
    response = client.post(
        "/api/sos?lang=en",
        data={
            "phone": "+919876543210",
            "contact_name": "Mom",
            "summary": "Person near ahead",
            "latitude": "28.6139",
            "longitude": "77.2090",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["channel"] == "whatsapp_link"
    assert data["whatsapp_url"].startswith("https://wa.me/919876543210?text=")
    assert "maps.google.com" in data["location_url"]


def test_sos_endpoint_auto_send_triggers_background_task(monkeypatch, client):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    called = {}

    async def fake_launch(digits, alert_text):
        called["digits"] = digits
        called["text"] = alert_text

    import app.routers.sos as sos_mod
    monkeypatch.setattr(sos_mod, "_launch_and_send_whatsapp", fake_launch)

    response = client.post(
        "/api/sos?lang=en",
        data={"phone": "+919876543210", "contact_name": "Mom", "summary": "Chair ahead", "auto_send": "true"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "sending"
    assert data["channel"] == "whatsapp_auto"
    assert called["digits"] == "919876543210"
    assert "Chair ahead" in called["text"]


def test_sos_endpoint_invalid_phone(client):
    response = client.post(
        "/api/sos",
        data={"phone": "123", "contact_name": "Mom"},
    )
    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_PHONE"


def test_sos_endpoint_uses_ip_location_fallback(monkeypatch, client):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv("DISABLE_WHATSAPP_GUI", "true")

    async def fake_ip_loc():
        return 28.6139, 77.2090, "New Delhi, Delhi"

    import app.routers.sos as sos_mod
    monkeypatch.setattr(sos_mod, "_get_approximate_ip_location", fake_ip_loc)

    response = client.post(
        "/api/sos?lang=en",
        data={"phone": "+919876543210", "contact_name": "Mom", "summary": "Hallway", "auto_send": "false"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "maps.google.com/?q=28.613900,77.209000" in data["location_url"]
    assert "Approximate Location (New Delhi, Delhi)" in data["message"]
