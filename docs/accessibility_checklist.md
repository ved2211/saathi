# Saathi Web Assistant - Accessibility Audit Checklist & Risk Assessment

This document provides a comprehensive accessibility testing checklist for screen-reader users (NVDA, JAWS, VoiceOver, TalkBack) and a risk assessment for non-visual navigation.

---

## 1. Screen Reader Usability Testing Checklist

### A. Non-Visual Navigation & Focus Order
- [x] **Tab Navigation**: All interactive controls are focusable via keyboard (`Tab` / `Shift+Tab`) with visible high-contrast focus rings (`outline: 4px solid var(--focus-ring)`).
- [x] **Focus Sequence**: Logical top-to-bottom order: Header -> Camera Viewfinder -> Result Card -> Scan Mode Buttons -> Secondary Actions -> History Log -> Settings.
- [x] **Landmark Elements**: HTML5 semantic landmarks used throughout (`<header>`, `<main>`, `<section>`, `<label>`, `<button>`).

### B. Screen Reader Output & Live Announcements
- [x] **ARIA Live Regions**: Screen reader live region (`#srAnnouncement` `aria-live="assertive"`) updates instantly when scan results or mode changes occur.
- [x] **Descriptive Labels**: Every button includes explicit `aria-label` describing both action and purpose (e.g., *"Describe Scene. Click to take a photo and hear a natural language description of your environment."*).
- [x] **Icon Exclusion**: Decorative emoji icons marked with `aria-hidden="true"` to prevent redundant screen reader speech.

### C. Audio Speech & Gesture Controls
- [x] **First-Run Audio Tutorial**: Spoken audio onboarding tutorial automatically plays on first application launch.
- [x] **Repeat Last Announcement**: Double-tap gesture or `R` / `Spacebar` key immediately re-speaks the latest announcement.
- [x] **Voice Command Controls**: Hands-free speech recognition (`SpeechRecognition`) triggered via `V` key or button press.

---

## 2. Top 10 Safety & Usability Risks (with Mitigation Strategies)

| # | Risk Description | Severity | Mitigation Strategy |
|---|---|---|---|
| **1** | **Over-reliance on obstacle alerts for physical safety** | **High** | Spoken disclaimer on launch clarifying app is an assistant and must not replace a cane or guide dog. |
| **2** | **Camera motion blur causing inaccurate object detection** | **Medium** | Frame downscaling to 1024px with confidence thresholds filtering low-quality detections. |
| **3** | **Audio notification spam during continuous live streaming** | **Medium** | Alert debouncing algorithm speaking **only** when a NEW or CHANGED hazard is detected. |
| **4** | **Ambient noise interfering with hands-free voice commands** | **Medium** | Keyword fuzzy matching with visual and spoken confirmation before executing actions. |
| **5** | **Low-light environment detection failures** | **Medium** | Image auto-contrast normalization in processing pipeline + fallback warning messages. |
| **6** | **Network dropouts disrupting server inference** | **Medium** | Automatic WebSocket backoff reconnection + offline fallback serving cached scan results. |
| **7** | **Inaccurate OCR reading of curved or stylized fonts** | **Low** | EasyOCR primary reader with Pytesseract fallback and confidence filtering (< 0.3). |
| **8** | **Browser TTS rate being too fast or slow for user** | **Low** | Persistent speech speed slider (0.5x – 2.0x) with voice command controls (*"faster"*, *"slower"*). |
| **9** | **Webcam selection on multi-camera devices** | **Low** | Defaulting to environment-facing camera (`facingMode: 'environment'`). |
| **10** | **Accidental tab navigation loss** | **Low** | Keyboard shortcuts (`R`, `V`, `Spacebar`, `Esc`) for quick non-visual interaction. |
