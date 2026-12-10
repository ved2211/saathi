import json

def test_websocket_live_stream(client, sample_image_bytes):
    with client.websocket_connect("/ws/live-stream") as websocket:
        # Send raw JPEG bytes
        websocket.send_bytes(sample_image_bytes)
        data = websocket.receive_json()
        assert data["status"] == "success"
        assert "objects" in data
        assert isinstance(data["objects"], list)

def test_websocket_invalid_bytes(client, invalid_file_bytes):
    with client.websocket_connect("/ws/live-stream") as websocket:
        websocket.send_bytes(invalid_file_bytes)
        data = websocket.receive_json()
        assert "error" in data
        assert data["code"] == "INVALID_IMAGE"
