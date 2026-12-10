# Saathi AI - Algorithms & Machine Learning Models Guide

This document lists and explains all **algorithms, machine learning models, and mathematical rules** implemented across the **Saathi AI** vision assistant codebase.

---

## 1. Scene Description & Vision-Language Algorithms

### A. BLIP / BLIP-2 (Bootstrapped Language-Image Pre-training)
- **Purpose**: Generates descriptive, natural language scene captions.
- **Core Algorithms & Components**:
  1. **Vision Transformer (ViT-L/14)**: Splits input images into $16 \times 16$ pixel patches, embedding them into visual tokens via self-attention layers.
  2. **Q-Former (Querying Transformer)**: Uses learnable query vectors and cross-attention mechanism to extract fixed-length visual features compatible with text decoders.
  3. **Autoregressive Text Decoder (OPT-2.7B / BERT)**: Generates text token by token using **Beam Search** or **Nucleus Sampling (Top-p)**.

---

## 2. Object & Hazard Detection Algorithms

### A. YOLOv8 (You Only Look Once v8)
- **Purpose**: Real-time multi-class object and physical obstacle detection.
- **Core Algorithms & Components**:
  1. **Anchor-Free Detection Head**: Directly predicts bounding box centers $(x, y)$, dimensions $(w, h)$, and class confidence scores without using predefined anchor boxes.
  2. **C2f Backbone & PAN-FPN Neck**: Multi-scale feature extraction for detecting both tiny objects and large obstacles.
  3. **Non-Maximum Suppression (NMS)**: Eliminates redundant overlapping bounding box proposals using **Intersection over Union (IoU)** thresholding ($\text{IoU} > 0.45$).

---

## 3. Spatial Geometry & Relative Distance Rules

### A. Horizontal Centroid Spatial Position Algorithm
- **Purpose**: Classifies detected objects into spatial zones (`left`, `center`, `right`).
- **Mathematical Formula**:
  - Horizontal Center: $X_c = \frac{x_{\min} + x_{\max}}{2}$
  - Relative Position Ratio: $r = \frac{X_c}{W_{\text{image}}}$
  - Classification Rule:
    $$\text{Position} = \begin{cases} \text{"left"} & \text{if } r < 0.35 \\ \text{"right"} & \text{if } r > 0.65 \\ \text{"center"} & \text{otherwise} \end{cases}$$

### B. Bounding Box Area Ratio Distance Estimation Algorithm
- **Purpose**: Estimates object proximity (`very close`, `near`, `far`).
- **Mathematical Formula**:
  - Bounding Box Area: $A_{\text{box}} = (x_{\max} - x_{\min}) \times (y_{\max} - y_{\min})$
  - Image Area: $A_{\text{img}} = W_{\text{image}} \times H_{\text{image}}$
  - Area Ratio: $\alpha = \frac{A_{\text{box}}}{A_{\text{img}}}$
  - Proximity Rule:
    $$\text{Distance Hint} = \begin{cases} \text{"very close"} & \text{if } \alpha \ge 0.18 \\ \text{"near"} & \text{if } 0.04 \le \alpha < 0.18 \\ \text{"far"} & \text{if } \alpha < 0.04 \end{cases}$$

---

## 4. Optical Character Recognition (OCR) Algorithms

### A. EasyOCR (CRAFT + ResNet-LSTM-CTC)
- **Purpose**: Detects and reads printed text, labels, and street signs.
- **Core Algorithms & Components**:
  1. **CRAFT (Character Region Awareness for Text Detection)**: Uses VGG-16 backbone to generate character region scores and affinity scores for grouping text lines.
  2. **ResNet Feature Extractor**: Extracts visual representations from cropped text bounding regions.
  3. **Bidirectional LSTM (BiLSTM)**: Models sequential character relationships.
  4. **CTC (Connectionist Temporal Classification) Greedy Decoder**: Decodes sequence probabilities into character text strings.

### B. Pytesseract (Tesseract OCR - Fallback Engine)
- **Purpose**: Secondary fallback OCR engine.
- **Core Algorithms**: Otsu's adaptive binarization, line finding, baseline fitting, and Tesseract LSTM character recognition.

---

## 5. Web Client Speech & Audio Processing Algorithms

### A. Web Speech API STT (SpeechRecognition)
- **Purpose**: Converts user spoken voice commands into text phrases (*"describe"*, *"detect obstacles"*, *"read text"*).
- **Core Algorithm**: Client-side Speech Recognition with pattern matching.

### B. Alert Debouncing Algorithm
- **Purpose**: Prevents audio spamming during continuous 500ms WebSocket live streaming.
- **Algorithm**: State comparison algorithm:
  ```text
  If new_warning != lastHazardWarning AND new_warning != "No obstacles detected":
      Speak warning aloud via TTS (interrupt = False)
      Update lastHazardWarning = new_warning
  ```

### C. Exponential Backoff Reconnection Algorithm
- **Purpose**: Automatically reconnects WebSocket live stream upon network loss.
- **Formula**: Delay $t_k = \min(1000 \times 2^k, 8000) \text{ ms}$ for attempt $k \in \{1..5\}$.

---

## 6. Image Preprocessing & Performance Algorithms

### A. Aspect-Ratio Preserving Downscaling Algorithm
- **Purpose**: Reduces upload latency by scaling down webcam frames before transmission.
- **Formula**: Maximum edge limit $M = 1024 \text{ px}$.
  $$\text{If } W > M \text{ or } H > M: \quad W_{\text{new}} = M, \quad H_{\text{new}} = \text{round}\left(\frac{H \times M}{W}\right)$$

### B. Singleton Model Lifespan Loading Algorithm
- **Purpose**: Eliminates per-request ML loading overhead. Loads PyTorch weights ONCE at startup via FastAPI `@asynccontextmanager`.
