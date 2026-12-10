# Saathi AI - Simple System Flowchart

```mermaid
flowchart TD
    A["📷 User Captures Camera Frame or Speaks Voice Command"] --> B["🌐 Saathi Web App (Browser Interface)"]
    
    B -->|"Sends Webcam Image (JPEG)"| C["⚡ FastAPI Server Backend"]
    
    C --> D{"Select Mode"}
    
    D -->|"Describe Scene"| E["🖼️ BLIP AI Model\n(Generates Natural Description)"]
    D -->|"Detect Obstacles"| F["⚠️ YOLOv8 Model\n(Identifies Hazards & Distance)"]
    D -->|"Read Text"| G["📄 EasyOCR Model\n(Extracts Printed Text & Signs)"]
    
    E --> H["💬 Formulate Spoken Hazard & Scene Summary"]
    F --> H
    G --> H
    
    H -->|"Returns JSON Output"| B
    
    B -->|"Speaks Aloud via SpeechSynthesis & Haptics"| I["🔊 Web Speech Audio Announcement"]
    
    I --> J["👤 Visually Impaired User Hears Spoken Description"]
```
