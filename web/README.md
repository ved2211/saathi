# Saathi Web Assistant - Accessible Vision Web Application

Saathi Web is a responsive, high-contrast, accessibility-first web application designed for visually impaired users to perceive their environment through natural language audio descriptions, object hazard detection, and OCR text reading.

## Features
- **Webcam Feed & Auto-Downscaling**: Real-time browser video stream downscaling frames to 1024px before server upload.
- **Web Speech API TTS**: On-device offline text-to-speech reading scan results, screen announcements, and hazard warnings aloud.
- **Web Speech API STT (Voice Control)**: Hands-free voice recognition allowing commands like *"describe"*, *"detect obstacles"*, *"read text"*, and *"full analysis"*.
- **Live Hazard WebSocket Stream**: Real-time continuous hazard alerts (`ws://localhost:8000/ws/live-stream`).
- **High-Contrast Theme**: WCAG AAA compliant Dark and Light high-contrast themes.
- **Full ARIA Accessibility**: Keyboard accessible with ARIA live regions (`aria-live="polite"`).

## Running the Web App

1. Ensure the FastAPI backend is running on `http://localhost:8000`:
   ```bash
   cd backend
   uvicorn app.main:app --reload
   ```

2. Serve the `web` directory using Python's built-in HTTP server:
   ```bash
   python -m http.server 8080 --directory web
   ```

3. Open your web browser (Chrome / Edge / Firefox) at:
   `http://localhost:8080`
