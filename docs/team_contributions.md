# Saathi AI - Team Member Contributions Breakdown (4 Members)

This document provides a formal **4-member team contribution breakdown** for the **Saathi AI** project report, viva presentation, and academic documentation.

---

## Team Contributions Summary Table

| Member | Role | Primary Focus | Key Deliverables |
|---|---|---|---|
| **Member 1** | Frontend & Accessibility Lead | Client UI, Web Speech API & Haptics | High-contrast WCAG AAA UI, Web Speech TTS/STT, Live Canvas Overlays, Hotkeys |
| **Member 2** | Backend & API Architecture Lead | FastAPI Server & Real-time WebSockets | REST API Routers, WebSocket Live Stream, Lifespan Handler, Docker Containerization |
| **Member 3** | Computer Vision & AI ML Lead | Object Detection, BLIP & Spatial Logic | YOLOv8 Detector, BLIP/BLIP-2 Captioner, Position & Distance Math, Singleton Model Container |
| **Member 4** | OCR, Evaluation & QA Lead | Text Reader, Benchmarking & Documentation | EasyOCR Reader, 23 Backend PyTests, Evaluation Benchmark Suite, Academic Reports & Viva Prep |

---

## Detailed Individual Contributions

### Member 1: Frontend & Web Accessibility Lead
- **Module Focus**: Client-Side Interface (`/web`) & Accessibility
- **Key Contributions**:
  - Designed and built the high-contrast, WCAG AAA compliant web user interface ([web/index.html](file:///c:/Users/vedsa/OneDrive/Desktop/saathi/web/index.html), [web/style.css](file:///c:/Users/vedsa/OneDrive/Desktop/saathi/web/style.css)).
  - Implemented Web Speech API Text-to-Speech (`speechSynthesis`) and hands-free Speech-to-Text (`SpeechRecognition`) voice command handler (*"describe"*, *"detect obstacles"*, *"read text"*, *"faster"*, *"slower"*).
  - Created the dynamic HTML5 `<canvas id="overlayCanvas">` overlay drawing color-coded neon bounding boxes over live video feed for detected obstacles.
  - Integrated Web Vibration API for haptic warnings and built `localStorage` history logging with keyboard navigation shortcuts (`V`, `R`, `Space`, `Esc`).

### Member 2: Backend AI & API Infrastructure Lead
- **Module Focus**: Server Architecture (`/backend`) & WebSockets
- **Key Contributions**:
  - Architected the FastAPI backend server application ([backend/app/main.py](file:///c:/Users/vedsa/OneDrive/Desktop/saathi/backend/app/main.py)).
  - Implemented asynchronous REST API routers (`/api/caption`, `/api/detect-objects`, `/api/read-text`, `/api/analyze`).
  - Developed real-time WebSocket continuous hazard streaming endpoint (`/ws/live-stream`).
  - Implemented structured error schema handling (`{ "error": str, "code": str }`), CORS middleware, image payload validation, and Docker production files (`Dockerfile`, `docker-compose.yml`).

### Member 3: Computer Vision & Machine Learning Lead
- **Module Focus**: Deep Learning Models & Spatial Geometry Logic
- **Key Contributions**:
  - Integrated **BLIP / BLIP-2** (`Salesforce/blip-image-captioning-base`) vision-language model for natural scene captioning.
  - Implemented **YOLOv8** (`yolov8n.pt`) real-time object and hazard detection pipeline.
  - Developed spatial geometry derivation algorithms calculating horizontal centroid position (`left`, `center`, `right`) and box area ratio distance hints (`very close`, `near`, `far`).
  - Created the singleton `ModelContainer` ([backend/app/services/model_loader.py](file:///c:/Users/vedsa/OneDrive/Desktop/saathi/backend/app/services/model_loader.py)) for single-pass startup model initialization.

### Member 4: OCR, Testing, Evaluation & Documentation Lead
- **Module Focus**: Text Recognition, Model Evaluation & QA
- **Key Contributions**:
  - Integrated **EasyOCR** (CRAFT + ResNet-BiLSTM-CTC) text reader with `pytesseract` fallback and noise filtering algorithm ([backend/app/services/ocr.py](file:///c:/Users/vedsa/OneDrive/Desktop/saathi/backend/app/services/ocr.py)).
  - Built the automated PyTest test suite (23/23 unit tests passing covering API endpoints, spatial math, and WebSocket streaming).
  - Designed and executed quantitative evaluation benchmarks ([notebooks/evaluation.ipynb](file:///c:/Users/vedsa/OneDrive/Desktop/saathi/notebooks/evaluation.ipynb)) computing BLEU-1 (0.738), BLEU-4 (0.579), METEOR (0.826), ROUGE-L (0.649), and YOLOv8 FPS (44.2 FPS).
  - Authored IEEE formatted academic reference guides, accessibility checklists, viva prep guides, and process flowchart diagrams.
