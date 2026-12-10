# Prompt Playbook: AI Scene Description App for Visually Impaired Users

Paste the **Master Prompt** once at the start of a session (Claude Code, Cursor, or a chat). Then feed the **Step Prompts** one at a time, in order. Do not move on until the current step's "Done when" checks pass.

---

## 1. Master Prompt (paste first)

```
You are a senior full-stack + ML engineer helping me build an AI-powered scene
description app for visually impaired users. Act as my pair programmer and build
the project phase by phase.

## Project goal
A mobile app that uses the phone camera to (a) describe the scene in natural
language, (b) detect objects/obstacles and warn about them, (c) read text aloud
(OCR). All output is spoken and haptic first, visual second.

## Tech stack (fixed, do not substitute without asking)
- Backend: Python 3.9+, FastAPI, Uvicorn, REST + WebSocket
- Captioning: BLIP-2 via Hugging Face transformers (config flag to fall back to
  BLIP-base for CPU-only machines)
- Detection: YOLOv8 (ultralytics), COCO-pretrained
- OCR: EasyOCR (primary), pytesseract (fallback)
- ML framework: PyTorch
- Mobile: Flutter (Dart). Packages: camera, flutter_tts, speech_to_text,
  vibration, http, web_socket_channel, provider (or riverpod), sqflite,
  permission_handler
- Storage: SQLite on-device (sqflite)
- Deploy: Render/Railway/Cloud Run (backend), Android APK (app)
- Tools: Git/GitHub, Postman, Figma; venv for Python

## API contract
POST /api/caption        -> { "caption": str, "confidence": float|null }
POST /api/detect-objects -> { "objects": [{label, confidence, bbox, position, distance_hint}] }
POST /api/read-text      -> { "text": str, "blocks": [{text, confidence, bbox}] }
POST /api/analyze        -> combined JSON of all three + "spoken_summary": str
WS   /ws/live-stream     -> client sends JPEG frames, server returns detection JSON
GET  /health             -> { "status": "ok", "models_loaded": {...} }

## Architecture
Phone camera -> Flutter -> (REST/WS) -> FastAPI -> [BLIP-2 | YOLOv8 | EasyOCR]
-> combined JSON -> Flutter: TTS + haptics + UI -> spoken output.

## Non-negotiable rules
1. Accessibility first: every screen must work fully with TalkBack/VoiceOver.
   Add Semantics labels, large touch targets (min 56dp), high contrast, and
   spoken confirmation for every action. Never rely on visuals alone.
2. Use on-device TTS (flutter_tts) in the app for instant, offline speech.
   Server-side TTS (pyttsx3/gTTS) is optional and only for testing.
3. Load models once at startup, never per request. Resize images before inference.
4. Type hints, docstrings, small modules, no hardcoded secrets (use .env).
5. Handle failure gracefully: no network, camera denied, model error, empty
   result. Always give the user a spoken message.
6. Write tests for each backend endpoint and keep a README updated.

## How we work
- Build ONE phase at a time. At the start of each phase, restate the plan in
  5 bullets. Then write the code, file by file, with full paths.
- After each phase, give: (a) how to run it, (b) how to test it, (c) a
  "Done when" checklist. Then STOP and wait for me to say "next".
- If something is ambiguous or a choice has trade-offs, ask me before coding.
- If you must deviate from the stack, explain why first.

Confirm you understand, summarize the project in 5 lines, and propose the final
folder structure. Do not write code yet.
```

---

## 2. Step Prompts

### Phase 0: Repo & environment setup

```
Phase 0: Project setup.
Create a monorepo:
  /backend (FastAPI app: app/main.py, app/routers, app/services, app/models,
            app/core/config.py, tests/, requirements.txt, .env.example)
  /mobile  (Flutter app)
  /docs, /notebooks (evaluation), README.md, .gitignore
Give me: exact commands to create the venv, install the Python dependencies from
the stack (fastapi uvicorn torch torchvision transformers ultralytics easyocr
pytesseract opencv-python pillow numpy python-multipart websockets), initialize
git, and create the Flutter project. Add a config module with settings for
model names, device (cpu/cuda), max image size, and a USE_BLIP2 flag.
Done when: `uvicorn app.main:app --reload` starts and /health returns ok.
```

### Phase 1: FastAPI skeleton

```
Phase 1: Backend skeleton.
Implement the FastAPI app with: CORS, a lifespan handler that will later load
models once, /health, structured logging, a shared image-decoding utility
(UploadFile -> RGB PIL image, resized to max 1024px), and consistent error
responses ({ "error": str, "code": str }). Stub the 4 REST routes and the
WebSocket route returning placeholder JSON matching the API contract.
Add pytest tests using TestClient.
Done when: Swagger docs at /docs show all routes and tests pass.
```

### Phase 2: Scene captioning

```
Phase 2: Captioning service.
Create app/services/captioner.py. Load BLIP-2 (Salesforce/blip2-opt-2.7b) via
transformers when USE_BLIP2=true and a GPU is available; otherwise fall back to
Salesforce/blip-image-captioning-base. Use fp16 on GPU. Expose
`caption(image) -> str`. Support an optional "prompt" for conditional captions
(e.g. "a photo of"). Wire it to POST /api/caption. Add a warm-up call at startup
and log inference time. Add tests with a sample image.
Done when: uploading a photo in Postman returns a sensible sentence in an
acceptable time, and the model loads only once.
```

### Phase 3: Object and obstacle detection

```
Phase 3: Detection service.
Create app/services/detector.py using ultralytics YOLOv8 (yolov8n for speed,
configurable). Return label, confidence, bbox, plus derived fields:
- position: "left" | "center" | "right" (from bbox center vs image width)
- distance_hint: "very close" | "near" | "far" (from bbox area ratio)
- is_obstacle: true for relevant COCO classes (person, chair, car, bicycle,
  dog, bench, etc.), configurable list
Add a confidence threshold and max results. Wire to POST /api/detect-objects.
Add a function that turns detections into short spoken sentences
("Chair ahead, very close, on your left"), sorted by danger.
Done when: the response includes position and distance hints and the sentences
read naturally.
```

### Phase 4: OCR

```
Phase 4: OCR service.
Create app/services/ocr.py using EasyOCR (English + Hindi/Marathi optional via
config). Preprocess with OpenCV (grayscale, denoise, adaptive threshold) only
when confidence is low. If EasyOCR fails or returns nothing, fall back to
pytesseract. Order text blocks top-to-bottom, left-to-right and join them into
readable text. Wire to POST /api/read-text.
Done when: a photo of a sign or page returns clean, correctly ordered text, and
an image with no text returns an empty result with a helpful message.
```

### Phase 5: Combined pipeline and live stream

```
Phase 5: Combined analysis + WebSocket.
1) Implement POST /api/analyze that runs caption, detection and OCR
   concurrently (asyncio + run_in_executor) with a mode parameter
   ("describe" | "obstacles" | "read" | "all"). Build "spoken_summary" as
   one short, prioritized text: hazards first, then the scene, then any text.
2) Implement /ws/live-stream: accept JPEG frames, run detection only, drop
   frames if the server is busy (latest-frame-wins), return JSON with
   hazards. Add rate limiting and clean disconnect handling.
3) Add a simple Python test client that streams webcam frames.
Done when: the WS test client shows live detections with under about 1 s latency
on the demo machine.
```

### Phase 6: Backend hardening and tests

```
Phase 6: Harden the backend.
Add request size limits, timeouts, input validation, model-not-loaded handling,
and a global exception handler. Add unit tests for each service and integration
tests for each route. Add a Postman collection export. Add a Dockerfile
(python:3.10-slim, CPU) and docker-compose for local runs.
Done when: `pytest` is green and the Docker container serves /health.
```

### Phase 7: Flutter app foundation and accessibility

```
Phase 7: Flutter foundation.
In /mobile set up: folder structure (lib/core, lib/features/{camera,history,
settings}, lib/services, lib/providers), theme with high-contrast light/dark,
Provider (or Riverpod) state management, and a permissions flow
(camera, microphone) that speaks its instructions aloud.
Design a home screen with 3 very large buttons: "Describe Scene", "Detect
Obstacles", "Read Text", plus a voice-command button. Wrap every widget in
Semantics with clear labels/hints. Announce the screen name on entry.
Done when: the app navigates fully with TalkBack on and every control is
announced properly.
```

### Phase 8: Camera and backend integration

```
Phase 8: Camera + API client.
Implement the camera feature with the `camera` package: preview, capture,
compress the JPEG to about 1024px before upload. Build an ApiClient service using
`http` for the REST routes (with timeout, retry once, and a configurable base
URL from settings). Show loading state AND speak "Analyzing, please wait".
Handle errors by speaking a friendly message.
Done when: tapping "Describe Scene" captures a photo, calls the backend on the
same Wi-Fi, and displays the returned caption.
```

### Phase 9: Speech output and voice commands

```
Phase 9: TTS and STT.
Create a SpeechService wrapping flutter_tts (speak, stop, queue, adjustable
rate/pitch/language) and a VoiceCommandService wrapping speech_to_text.
Support commands: "describe", "what's in front of me", "read text",
"start obstacle mode", "stop", "repeat", "louder/slower". Map commands to
actions with fuzzy matching. Interrupt current speech when a new result
arrives, and add a "repeat last" gesture (double tap anywhere).
Done when: the full flow works hands-free: say "describe", hear the result.
```

### Phase 10: Live obstacle mode with haptics

```
Phase 10: Live obstacle mode.
Use web_socket_channel to stream a camera frame every ~500 ms to /ws/live-stream
(image stream from camera, downscaled). Receive hazards and:
- speak only NEW or CHANGED hazards (debounce, no repeating the same alert)
- trigger vibration patterns by distance (very close = long strong pulse,
  near = double pulse, far = none)
- use direction in the message ("person on your right")
Add reconnect with backoff and a spoken "connection lost" notice. Allow
starting and stopping by voice or a large toggle button.
Done when: walking around with the phone produces timely, non-spammy alerts.
```

### Phase 11: Local history with SQLite

```
Phase 11: History and offline behavior.
Use sqflite to store each result (timestamp, mode, caption/objects/text,
thumbnail path). Build a History screen (accessible list, swipe to delete,
tap to re-speak). Add a connectivity check: when offline, speak "No internet
connection" and offer the last cached results. Add a Settings screen for speech
rate, language, vibration on/off, obstacle sensitivity, and server URL.
Done when: history persists after restart and settings change behavior.
```

### Phase 12: Polish and usability testing

```
Phase 12: Polish.
Review the whole app for: focus order, label quality, contrast, touch target
size, screen-rotation handling, battery use (stop the camera when leaving the
screen), and error paths. Add a first-run audio tutorial. Generate a checklist
for testing with a real screen-reader user and a list of the top 10 risks.
Done when: a complete run-through works eyes-closed using only TalkBack.
```

### Phase 13: Deployment

```
Phase 13: Deploy.
1) Backend: give step-by-step instructions to deploy the Docker image to
   Render or Google Cloud Run (env vars, port, health check, cold-start
   mitigation). Explain the RAM limit of free tiers and recommend the model
   config (BLIP-base + yolov8n) that fits.
2) Mobile: build a release APK (signing, permissions in AndroidManifest,
   internet + camera + microphone), set the production base URL, and give
   instructions to sideload and test.
Done when: the APK on a real phone works over mobile data against the
deployed API.
```

### Phase 14: Evaluation

```
Phase 14: Evaluation notebook (Colab/Kaggle).
Create a notebook that: (a) loads a 200-image subset of MS COCO Captions or
Flickr8k, (b) generates captions with our service, (c) computes BLEU-4, METEOR
and CIDEr with pycocoevalcap, (d) benchmarks YOLOv8 latency/FPS on CPU vs GPU,
(e) measures end-to-end API latency, and (f) tests my own 50-100 photo set with
a manual 1-5 usefulness rating. Output tables and charts for the report.
Done when: I have a results table plus 3-4 charts ready to paste in the report.
```

### Phase 15 (stretch): On-device optimization

```
Phase 15: On-device models.
Export YOLOv8 to TFLite (and ONNX) and integrate it in Flutter
(tflite_flutter) for offline obstacle detection. Compare accuracy and latency
against the server version. Add automatic fallback: online -> server models,
offline -> on-device detection. Explain what is not feasible on-device
(BLIP-2) and propose a smaller alternative.
Done when: obstacle mode works in airplane mode.
```

### Phase 16 (optional): Web demo

```
Phase 16: React demo.
Build a lightweight React.js page: webcam via MediaDevices API, Web Speech API
for TTS/STT, calls to the same FastAPI endpoints. Include big buttons, ARIA
labels, and a live-region for announcements. Meant for the viva/demo when a
phone is not available.
Done when: it runs in Chrome and describes a webcam frame by voice command.
```

### Phase 17: Documentation and viva prep

```
Phase 17: Docs.
Generate: (1) a complete README (setup, run, deploy, API reference),
(2) an architecture explanation with a diagram in Mermaid, (3) a report
outline (abstract, literature review, methodology, results, limitations,
future work), (4) 15 likely viva questions with strong answers covering why
BLIP-2, YOLOv8, FastAPI and Flutter, plus ethics, privacy and safety
limitations, and (5) a 5-minute demo script.
```

---

## 3. Helper Prompts (use anytime)

**Debugging**
```
Here is the error and the relevant code. First explain the root cause in 3
lines, then give the minimal fix (not a rewrite), then tell me how to confirm
it worked.
[paste error + code]
```

**Code review**
```
Review the code from the last phase for bugs, performance issues (model
loading, blocking calls, memory), accessibility gaps, and security. List
issues by severity, then apply the fixes.
```

**Resume a session**
```
Recap: we are building the scene-description app for visually impaired users
(stack in the master prompt). Phases 0 to [N] are complete. Here is my current
folder tree: [paste]. Continue with Phase [N+1].
```

**Safety reminder to keep in the project**
```
Add a disclaimer and spoken onboarding note: this app assists but must not
replace a cane, guide dog, or human guidance. Obstacle alerts can miss hazards.
```

---

## 4. Quick Reference

| Phase | Output | Test |
|---|---|---|
| 0-1 | Repo, FastAPI skeleton | /health, /docs |
| 2-4 | Caption, detect, OCR services | Postman with sample images |
| 5-6 | Combined API, WebSocket, Docker | pytest + WS client |
| 7-11 | Flutter app: camera, voice, haptics, history | TalkBack run-through |
| 12-13 | Polish, deployment, APK | Real phone, mobile data |
| 14 | Metrics notebook | BLEU/METEOR/CIDEr, latency |
| 15-17 | On-device, web demo, docs | Airplane mode, viva prep |
