# Saathi AI Vision Assistant - Comprehensive Viva Exam Preparation Guide

This guide contains 15 detailed Viva Examination questions with high-score answers, system architecture Mermaid diagrams, and a 5-minute live viva project demo script.

---

## 1. System Architecture Diagram (Mermaid)

```mermaid
sequenceDiagram
    autonumber
    actor User as Visually Impaired User
    participant WebApp as Saathi Web App (Browser)
    participant SpeechAPI as Web Speech API (TTS/STT)
    participant FastAPI as FastAPI Server (Python 3.10)
    participant Models as ML Container (BLIP-2 / YOLOv8 / EasyOCR)

    User->>WebApp: Speaks Voice Command ("Describe Scene") or clicks button
    WebApp->>SpeechAPI: Parses command via SpeechRecognition
    SpeechAPI-->>WebApp: Emits Action Trigger ("Describe Scene")
    WebApp->>WebApp: Captures WebCam Frame & Resizes to 1024px JPEG
    WebApp->>FastAPI: POST /api/caption (Multipart Image Payload)
    FastAPI->>Models: Passes RGB Image to loaded BLIP Model
    Models-->>FastAPI: Generates Natural Language Caption
    FastAPI-->>WebApp: Returns JSON { "caption": "...", "confidence": null }
    WebApp->>SpeechAPI: Speaks Caption Aloud via speechSynthesis
    SpeechAPI-->>User: Spoken Audio Announcement
```

---

## 2. Top 15 Viva Examination Questions & Answers

### Q1: Why did you choose BLIP-2 / BLIP-base over traditional CNN-LSTM models for scene captioning?
> **Answer**: Traditional CNN-LSTM models (like Show and Tell) produce generic, repetitive captions and lack deep semantic understanding. BLIP-2 (Bootstrapped Language-Image Pre-training) leverages a lightweight Q-Former to bridge a frozen image encoder (ViT) with a Large Language Model (LLM like OPT-2.7B). This generates rich, context-aware natural descriptions essential for visually impaired users. On CPU environments, our system falls back to `Salesforce/blip-image-captioning-base` to maintain sub-second response times.

### Q2: Why YOLOv8 for object and obstacle detection instead of Faster R-CNN or SSD?
> **Answer**: Visually impaired navigation requires sub-100ms real-time detection. Faster R-CNN relies on a two-stage region proposal network which is too slow (150–300ms on CPU). YOLOv8 is an anchor-free single-stage detector delivering 40+ FPS with high mean Average Precision (mAP) on COCO classes, allowing instant spatial hazard alerts.

### Q3: How do you derive spatial position ('left', 'center', 'right') and distance hints ('very close', 'near', 'far') from bounding boxes?
> **Answer**: We compute spatial position by calculating the horizontal center $X_c = \frac{x_{\min} + x_{\max}}{2}$ of the bounding box relative to total image width $W$. If $\frac{X_c}{W} < 0.35$, it is assigned `"left"`; if $> 0.65$, `"right"`; otherwise `"center"`. Distance hints are derived from the bounding box area $A_{\text{box}}$ relative to image area $A_{\text{img}}$. Area ratio $\ge 0.18$ indicates `"very close"`, $\ge 0.04$ indicates `"near"`, and $< 0.04$ indicates `"far"`.

### Q4: Why use EasyOCR as primary reader with Pytesseract as fallback?
> **Answer**: Tesseract performs poorly on natural scene text (curved signs, ambient lighting, low contrast) because it expects clean document scans. EasyOCR uses a CRAFT text detector and ResNet-LSTM-CTC recognition pipeline, offering superior scene text detection. Pytesseract serves as a fallback engine if EasyOCR is unavailable.

### Q5: Why FastAPI over Flask or Django for the backend?
> **Answer**: FastAPI is built on Starlette and Pydantic, natively supporting asynchronous Python (`async`/`await`) and ASGI servers (Uvicorn). This allows high-throughput concurrency, automatic OpenAPI Swagger documentation, and native WebSocket support (`/ws/live-stream`), which Flask lacks out of the box.

### Q6: How do you prevent model reloading overhead on every incoming HTTP request?
> **Answer**: We implement an async lifespan context manager (`@asynccontextmanager`) in `main.py` backing a singleton `ModelContainer` in `app/services/model_loader.py`. Models are loaded **ONCE** into memory during application startup and remain in memory for inference calls.

### Q7: Why use browser Web Speech API (TTS & STT) instead of server-side TTS (gTTS/pyttsx3)?
> **Answer**: Browser Web Speech API (`window.speechSynthesis` and `SpeechRecognition`) performs speech processing client-side. This eliminates network latency for audio payload transfers, enables instant offline speech synthesis, and allows the user to adjust speech speed/pitch on the fly.

### Q8: How does your live stream hazard scanner prevent audio alert spamming?
> **Answer**: In `/ws/live-stream` continuous mode (streaming frames every 500ms), we implement an alert debouncing algorithm. The system tracks the last spoken hazard string (`lastHazardWarning`) and speaks **only** when a NEW or CHANGED hazard is detected, preventing continuous repetitive speech alerts.

### Q9: How does the system handle network disconnects during live streaming?
> **Answer**: `app.js` implements exponential backoff reconnection logic (retrying after 1s, 2s, 4s...) up to 5 attempts, while speaking an immediate vocal announcement: *"Live stream connection lost. Attempting reconnection."*

### Q10: How do you ensure high-contrast accessibility (WCAG AAA) for visually impaired users with residual vision?
> **Answer**: We implement a High-Contrast design system (`style.css`) with WCAG AAA compliant contrast ratios (yellow `#FFD600`, cyan `#00E5FF`, green `#00E676` on dark background `#121212`), large touch targets exceeding 64px height, and clear outline focus rings (`outline: 4px solid var(--focus-ring)`).

### Q11: How do keyboard shortcuts and gestures assist non-visual users?
> **Answer**: Pressing `R` or `Spacebar` or double-tapping anywhere on the screen immediately re-speaks the latest announcement. Pressing `V` or `M` activates hands-free voice commands. Pressing `Escape` stops ongoing audio.

### Q12: What noise cleaning steps are applied to raw OCR output?
> **Answer**: In `clean_text_blocks()`, we filter out tokens with confidence $< 0.3$, empty strings, and non-alphanumeric single-character noise (e.g. random punctuation dots or symbols).

### Q13: How does the system handle offline network status?
> **Answer**: We listen to `window.ononline` and `window.onoffline` events. When offline, the app announces *"No internet connection"* and displays/re-speaks the latest cached scan results from `localStorage`.

### Q14: What safety disclaimers and ethical considerations are embedded in the app?
> **Answer**: An automated onboarding audio tutorial informs users that the application assists perception but must not replace a white cane, guide dog, or human guidance.

### Q15: What are the main system limitations and future improvements?
> **Answer**: Current limitations include high memory footprint for BLIP-2 on free cloud tiers and webcam performance in pitch-black environments. Future work includes exporting YOLOv8 to TFLite/ONNX for 100% offline edge processing in WebAssembly.

---

## 3. 5-Minute Live Viva Demo Script

| Time | Action | What to Say / Demonstrate |
| :--- | :--- | :--- |
| **0:00 - 1:00** | **Introduction & Architecture** | *"Good morning. I am presenting Saathi, an accessible AI vision assistant for visually impaired users. It combines BLIP-2 captioning, YOLOv8 spatial hazard detection, and EasyOCR text reading with Web Speech API TTS."* |
| **1:00 - 2:00** | **Describe Scene Demo** | Point webcam at room/desk. Click **Describe Scene** or press `V` and say *"Describe"*. Show backend log generating caption and browser speaking result aloud. |
| **2:00 - 3:00** | **Detect Obstacles & Spatial Hints** | Click **Detect Obstacles**. Show spatial output: *"Chair very close on your left. Person near in center."* Highlight how bounding box geometry computes spatial direction and distance. |
| **3:00 - 4:00** | **Read Text & Voice Controls** | Hold up a sign or document. Click **Read Text**. Show clean OCR text output. Demonstrate pressing `R` or `Spacebar` to re-speak the last announcement aloud hands-free. |
| **4:00 - 5:00** | **Live Stream & Conclusion** | Click **START LIVE STREAM**. Show continuous 500ms WebSocket streaming with alert debouncing. Summarize 23/23 passing unit tests and benchmark results. |
