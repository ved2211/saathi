# Saathi AI Vision Assistant - Project Flowchart Diagrams

This document presents the formal flowcharts and process diagrams for the **Saathi AI** accessible web application. The diagrams cover system architecture, voice command processing, computer vision AI pipelines, real-time live streaming hazard alerts, and model lifespan management.

---

## 1. Overall System Data Flow & Architecture

```mermaid
flowchart TD
    subgraph Client["Browser Client (Web Application)"]
        User(["Visually Impaired User"])
        WebCam["Webcam Video Stream\n(HTML5 MediaDevices API)"]
        STT["Web Speech STT\n(SpeechRecognition)"]
        TTS["Web Speech TTS\n(SpeechSynthesis)"]
        Haptics["Web Vibration API\n(Haptic Feedback)"]
        UI["Accessible WCAG AAA UI\n(Large Target Buttons / Key Shortcuts)"]
        Canvas["Snapshot Canvas\n(1024px Downscaling)"]
        Overlay["Live Bounding Box Overlay\n(Neon Canvas Layer)"]
    end

    subgraph Backend["FastAPI Server Backend (Python)"]
        Router["API Router\n(/api/caption, /api/detect-objects, /api/read-text, /api/analyze)"]
        WSRouter["WebSocket Router\n(/ws/live-stream)"]
        Lifespan["FastAPI Lifespan Manager"]
        SpatialUtil["Spatial Derivation Engine\n(Left/Center/Right & Distance Hints)"]
    end

    subgraph Models["Singleton AI Model Container"]
        BLIP["BLIP / BLIP-2\n(Scene Captioner)"]
        YOLO["YOLOv8 Object Detector\n(Obstacle Classification)"]
        OCR["EasyOCR / Pytesseract\n(Text Reader)"]
    end

    User -->|Voice Commands / Hotkeys| STT
    User -->|Touch / Click| UI
    STT -->|Parsed Command| UI
    UI -->|Trigger Scan| Canvas
    WebCam -->|Video Frames| Canvas

    Canvas -->|Multipart JPEG POST| Router
    WebCam -->|500ms Frame Stream| WSRouter

    Lifespan -->|Startup Single Load| BLIP & YOLO & OCR

    Router -->|Image Payload| BLIP
    Router -->|Image Payload| YOLO
    Router -->|Image Payload| OCR
    WSRouter -->|Frame Bytes| YOLO

    YOLO -->|Bounding Box & Class| SpatialUtil
    SpatialUtil -->|Spatial Objects & Hazard Warning| Router & WSRouter

    Router -->|JSON Summary & Detections| UI
    WSRouter -->|JSON Hazard Alert| UI

    UI -->|Spoken Announcement| TTS
    UI -->|Hazard Vibration| Haptics
    UI -->|Draw Bounding Boxes| Overlay
    TTS -->|Audio Output| User
    Haptics -->|Tactile Alert| User
```

---

## 2. Voice Command & User Interaction Flowchart

```mermaid
flowchart TD
    Start([User Initiates Action]) --> InputType{Interaction Channel?}
    
    InputType -->|KeyPress / Click| ButtonClick[Click Mode Button or Press Key]
    InputType -->|Voice Command| SpeechListen[Press V or Say 'Saathi']

    SpeechListen --> STTStart[Web Speech API Listening...]
    STTStart --> STTResult{Recognized Speech Phrase?}

    STTResult -->|'describe' / 'scene'| ModeDescribe[Mode: Describe Scene]
    STTResult -->|'obstacle' / 'hazard'| ModeObstacles[Mode: Detect Obstacles]
    STTResult -->|'read' / 'text' / 'sign'| ModeReadText[Mode: Read Text]
    STTResult -->|'full' / 'analyze'| ModeFullAnalyze[Mode: Full Analysis]
    STTResult -->|'live stream' / 'start stream'| ModeLiveStart[Toggle Live Stream ON]
    STTResult -->|'stop' / 'cancel'| ModeStop[Stop Audio & Live Stream]
    STTResult -->|'faster' / 'slower'| ModeSpeed[Adjust Speech Speed Rate]
    STTResult -->|Unrecognized| VoiceRetry[Announce: 'Command not recognized']

    ButtonClick -->|Button Click| ActionExecute
    ModeDescribe --> ActionExecute[Execute Mode Scan Function]
    ModeObstacles --> ActionExecute
    ModeReadText --> ActionExecute
    ModeFullAnalyze --> ActionExecute
    ModeLiveStart --> ActionLive[Start WebSocket Hazard Loop]
    ModeStop --> ActionStop[Cancel TTS & Close WebSocket]
    ModeSpeed --> ActionSpeed[Update localStorage & SpeechUtterance]

    ActionExecute --> CaptureFrame[Capture WebCam Frame & Downscale to 1024px JPEG]
    CaptureFrame --> ShowOverlay[Show 'Analyzing Scene...' Loading Banner]
    ShowOverlay --> SendHTTP[Send HTTP POST to FastAPI Backend]
    SendHTTP --> ProcessResponse[Receive JSON Output Payload]
    ProcessResponse --> SpeakResult[Announce Output via Web Speech TTS]
    ProcessResponse --> RenderUI[Update Result Card & Save to Local History Log]
    SpeakResult --> Finish([Done])
```

---

## 3. Computer Vision AI Processing Pipeline

```mermaid
flowchart TD
    InputFrame[/Uploaded Image Payload/] --> Decode[Decode JPEG Bytes into RGB PIL Image]
    Decode --> CheckLoaded{Are AI Models Loaded?}

    CheckLoaded -->|No| AutoLoad[Trigger On-Demand Model Initialization]
    AutoLoad --> CheckSuccess{Load Successful?}
    CheckSuccess -->|No| ReturnFallback[Return Graceful Fallback Stub Response]
    CheckSuccess -->|Yes| ParallelExec[Proceed to Model Execution]
    CheckLoaded -->|Yes| ParallelExec

    subgraph Pipeline["Multi-Modal ML Inference"]
        ParallelExec --> RouteEndpoint{Target Endpoint?}

        RouteEndpoint -->|/api/caption| BLIPExec[BLIP Image Captioner]
        BLIPExec --> GenCaption[Generate Natural Language Caption String]

        RouteEndpoint -->|/api/detect-objects| YOLOExec[YOLOv8 Detector]
        YOLOExec --> BBoxExtraction[Extract Bounding Boxes & Confidence Scores]

        RouteEndpoint -->|/api/read-text| OCRExec[EasyOCR Engine]
        OCRExec --> TextExtraction[Detect Text Regions & Perform CTC Decoding]

        RouteEndpoint -->|/api/analyze| MultiExec[Run BLIP + YOLOv8 + EasyOCR]
        MultiExec --> CombineMulti[Merge Caption + Hazards + Scene Text]
    end

    BBoxExtraction --> SpatialCalc[Calculate Horizontal Center Xc & Box Area Ratio]
    SpatialCalc --> Derivation[Derive Position: left / center / right\nDerive Distance Hint: very close / near / far]
    Derivation --> HazardFilter{Is Class an Obstacle & Near?}
    HazardFilter -->|Yes| FlagObstacle[Set is_obstacle = True & Priority Hazard]
    HazardFilter -->|No| FlagNormal[Set is_obstacle = False]

    FlagObstacle & FlagNormal --> FormatWarning[Format Spoken Natural Hazard Sentence]

    GenCaption --> FinalJSON[/Return JSON Response/]
    FormatWarning --> FinalJSON
    TextExtraction --> FinalJSON
    CombineMulti --> FinalJSON
```

---

## 4. Real-Time WebSocket Live Stream Hazard Alert Flowchart

```mermaid
flowchart TD
    WSStart([User Clicks 'START LIVE STREAM']) --> EstablishWS[Establish WebSocket Connection to /ws/live-stream]
    EstablishWS --> WSOpen{Connection Established?}

    WSOpen -->|No| RetryBackoff[Exponential Backoff Reconnect Attempt 1..5]
    RetryBackoff --> EstablishWS

    WSOpen -->|Yes| StartLoop[Start 500ms Frame Timer Loop]
    
    StartLoop --> GrabFrame[Capture 480px WebCam Frame]
    GrabFrame --> SendBytes[Send Binary JPEG Blob over WebSocket]
    SendBytes --> ServerRecv[Backend Receives Frame Bytes]

    ServerRecv --> YOLOLive[YOLOv8 Fast Inference Pass]
    YOLOLive --> ComputeSpatial[Derive Positions & Distance Hints]
    ComputeSpatial --> FilterHazards[Filter Priority Obstacles]
    FilterHazards --> GenWarning[Generate Spoken Warning String]

    GenWarning --> SendWSResponse[Send JSON Message to Client]

    SendWSResponse --> ClientRecv[Client Receives WS Message]
    ClientRecv --> RenderOverlay[Draw Neon Bounding Boxes on Overlay Canvas]

    RenderOverlay --> CheckHaptics{Any 'very close' or 'near' hazard?}
    CheckHaptics -->|Yes| TriggerVib[Trigger Haptic Pattern via Web Vibration API]
    CheckHaptics -->|No| SkipVib[Skip Haptics]

    TriggerVib & SkipVib --> DebounceCheck{Is Warning New & Different from Last Alert?}

    DebounceCheck -->|Yes| SpeakHazard[Speak Hazard Aloud via TTS interrupt=False]
    SpeakHazard --> UpdateLast[Update lastHazardWarning State]
    DebounceCheck -->|No| SkipSpeech[Suppress Duplicate Speech Alert]

    UpdateLast & SkipSpeech --> LoopCheck{Is Live Stream Active?}
    LoopCheck -->|Yes| StartLoop
    LoopCheck -->|No| CloseWS[Close WebSocket Channel & Clear Overlay Canvas]
    CloseWS --> WSEnd([Live Stream Stopped])
```

---

## 5. Model Lifespan & Singleton Initialization Flowchart

```mermaid
flowchart TD
    AppStart([FastAPI Application Launch]) --> LifespanTrigger[Execute @asynccontextmanager Lifespan Handler]
    LifespanTrigger --> EnvCheck{SKIP_MODEL_LOAD env var set?}

    EnvCheck -->|True| TestBypass[Skip Heavy Loading for Rapid Unit Tests]
    TestBypass --> AppReady([FastAPI Server Ready])

    EnvCheck -->|False| ContainerInit[Initialize ModelContainer Singleton]

    subgraph Preload["Preloading Models at Startup"]
        ContainerInit --> LoadBLIP[Load BLIP / BLIP-2 Weights onto Device]
        LoadBLIP --> WarmupBLIP[Perform BLIP Warm-up Inference Pass]
        
        WarmupBLIP --> LoadYOLO[Load YOLOv8 Weights onto Device]
        LoadYOLO --> WarmupYOLO[Perform YOLOv8 Warm-up Inference Pass]

        WarmupYOLO --> LoadOCR[Initialize EasyOCR Reader]
        LoadOCR --> WarmupOCR[Perform EasyOCR Warm-up Pass]
    end

    WarmupOCR --> SetStatus[Set is_loaded = True for all models]
    SetStatus --> AppReady

    AppReady --> ServeRequests[Serve REST & WebSocket Requests]

    AppShutdown([FastAPI Server Shutdown]) --> UnloadModels[Unload PyTorch Weights & Clear Memory]
    UnloadModels --> End([Server Offline])
```
