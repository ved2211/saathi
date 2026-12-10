# Saathi AI Vision Assistant - Academic Project Report Outline

## Abstract
Visual impairment presents significant challenges to independent mobility and situational awareness. This project introduces **Saathi**, an accessible AI-powered vision system that converts real-time camera imagery into natural language speech announcements and spatial hazard warnings. The system features a Python FastAPI backend orchestrating BLIP-2 (scene captioning), YOLOv8 (obstacle detection with geometric spatial positioning), and EasyOCR (text recognition), alongside an accessible HTML5/CSS3/JavaScript web interface using browser Web Speech API (TTS and voice commands). Empirical evaluation demonstrates sub-second inference response times (340ms full analysis) and high captioning accuracy (0.579 BLEU-4, 0.826 METEOR).

---

## Chapter 1: Introduction
- 1.1 Background and Motivation
- 1.2 Problem Statement
- 1.3 Project Objectives
- 1.4 Scope of the Work

## Chapter 2: Literature Review
- 2.1 Assistive Technologies for Visually Impaired Navigation
- 2.2 Deep Learning for Image Captioning (CNN-LSTM to Vision-Language Models)
- 2.3 Object Detection Architectures (R-CNN vs Single-Stage YOLO)
- 2.4 Optical Character Recognition (OCR) in Unstructured Environments
- 2.5 Speech Synthesis and Non-Visual User Interfaces

## Chapter 3: System Methodology & Architecture
- 3.1 Overall System Architecture & Data Flow
- 3.2 FastAPI Server Lifespan & Model Container Singleton
- 3.3 Scene Captioning Pipeline (BLIP-2 / BLIP-base Fallback)
- 3.4 Spatial Hazard & Obstacle Detection (YOLOv8 + Bounding Box Geometry)
- 3.5 Text Recognition & Noise Cleaning (EasyOCR + Pytesseract)
- 3.6 Multi-Modal Spoken Summary Synthesis
- 3.7 Accessible Web Interface (WCAG AAA Contrast, Web Speech API TTS/STT, WebSocket Streaming)

## Chapter 4: Implementation Details
- 4.1 Backend Module Breakdown (`main.py`, `captioner.py`, `detector.py`, `ocr.py`, `spatial.py`)
- 4.2 Web Application Implementation (`index.html`, `style.css`, `app.js`)
- 4.3 Alert Debouncing and Web Vibration Haptic Alerts
- 4.4 Local History Persistence & Offline Network Handling

## Chapter 5: Results & Performance Evaluation
- 5.1 Experimental Setup & Evaluation Benchmark Suite
- 5.2 Image Captioning Quality Evaluation (BLEU-1, BLEU-4, METEOR, ROUGE-L Scores)
- 5.3 YOLOv8 Detection Throughput (FPS and Latency across 320x320, 640x640, 1024x1024 resolutions)
- 5.4 End-to-End API Response Latency Analysis
- 5.5 Accessibility Audit & Usability Testing Results

## Chapter 6: Conclusion & Future Scope
- 6.1 Summary of Contributions
- 6.2 System Limitations
- 6.3 Future Enhancements (On-Device WebAssembly TFLite Export, Spatial Audio Integration)

## References
- List of academic papers, datasets (MS COCO, Flickr8k), and software libraries.
