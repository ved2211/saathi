# Saathi - AI Scene Description & Hazard Assistant Web Application

Saathi is an accessibility-first AI vision web application designed for visually impaired users. It combines computer vision (BLIP-2 / BLIP-base scene captioning, YOLOv8 object & obstacle detection with spatial hints, and EasyOCR text recognition) with browser Web Speech API Text-To-Speech (TTS) and hands-free voice commands.

---

## 1. System Architecture

```text
Browser WebCam / Audio
       │
       ▼
Saathi Web App (/web)  ◄── Web Speech API (TTS & Voice Control)
       │
 (REST & WebSockets)
       │
       ▼
FastAPI AI Backend (/backend)
 ├── BLIP-2 / BLIP-base (Scene Captioner)
 ├── YOLOv8 (Obstacle Detector & Spatial Reasoning)
 └── EasyOCR / Pytesseract (Text Reader)
```

---

## 2. Project Structure

```text
saathi/
├── backend/                  # FastAPI AI Server
│   ├── app/
│   │   ├── main.py           # FastAPI app entry point & lifespan model loader
│   │   ├── core/             # Config, logging, error handling
│   │   ├── models/           # Pydantic data schemas
│   │   ├── routers/          # REST routes & WebSocket endpoint
│   │   ├── services/         # BLIP-2, YOLOv8, EasyOCR model services
│   │   └── utils/            # Image downscaling & spatial reasoning
│   ├── tests/                # Pytest unit & integration test suite (23 tests)
│   ├── Dockerfile
│   └── requirements.txt
│
├── web/                      # Accessible Web Application Frontend
│   ├── index.html            # High-contrast WCAG AAA HTML5 interface
│   ├── style.css             # Responsive high-contrast CSS design system
│   ├── app.js                # WebCam, Web Speech API TTS/STT, REST & WS client
│   └── README.md
│
├── docker-compose.yml
├── README.md
└── .gitignore
```

---

## 3. Quick Start Guide

### Step 1: Start the Backend AI Server
```bash
cd backend
python -m venv venv
# Windows: .\venv\Scripts\Activate.ps1 | Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
- API Docs: `http://localhost:8000/docs`
- Health Endpoint: `http://localhost:8000/health`

### Step 2: Serve the Web Application
```bash
python -m http.server 8080 --directory web
```
Open **Chrome**, **Edge**, or **Firefox** at `http://localhost:8080`.

### Step 3: Run Backend Tests
```bash
pytest backend/tests
```

---

## 4. Web Application Features

- 📷 **Describe Scene**: Takes a webcam snapshot and speaks a natural language description of your environment.
- ⚠️ **Detect Obstacles**: Scans for physical hazards (chairs, doors, people, cars) and speaks directional warnings (*"Chair very close on your left"*).
- 📄 **Read Text**: Extracts text, signs, labels, or document text using OCR and reads it aloud.
- ✨ **Full Analysis**: Generates a multi-modal combined spoken summary.
- 📹 **Live Hazard Stream**: Continuous real-time WebSocket camera scanning.
- 🎤 **Voice Commands**: Hands-free controls—say *"describe"*, *"detect obstacles"*, *"read text"*, or *"stop"*.
