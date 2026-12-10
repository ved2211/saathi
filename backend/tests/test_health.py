def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "models_loaded" in data
    assert isinstance(data["models_loaded"], dict)
    assert "caption" in data["models_loaded"]
    assert "detection" in data["models_loaded"]
    assert "ocr" in data["models_loaded"]
