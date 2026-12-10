/**
 * Saathi Web Vision Assistant JavaScript Client
 * Phase 12: Polish, Accessibility Audit, First-Run Audio Tutorial & Safety Disclaimers
 */

document.addEventListener('DOMContentLoaded', () => {
  // DOM Elements
  const webcam = document.getElementById('webcam');
  const canvas = document.getElementById('snapshotCanvas');
  const overlayBanner = document.getElementById('overlayBanner');
  const overlayText = document.getElementById('overlayText');
  const resultCard = document.getElementById('resultCard');
  const resultText = document.getElementById('resultText');
  const distanceGrid = document.getElementById('distanceGrid');
  const nearestDistanceBadge = document.getElementById('nearestDistanceBadge');
  const safePathBanner = document.getElementById('safePathBanner');
  const speakDistancesBtn = document.getElementById('speakDistancesBtn');
  const srAnnouncement = document.getElementById('srAnnouncement');

  const offlineBadge = document.getElementById('offlineBadge');
  const offlineText = document.getElementById('offlineText');
  const healthBadge = document.getElementById('healthBadge');
  const healthText = document.getElementById('healthText');
  const themeToggleBtn = document.getElementById('themeToggleBtn');

  const btnDescribe = document.getElementById('btnDescribe');
  const btnObstacles = document.getElementById('btnObstacles');
  const btnReadText = document.getElementById('btnReadText');
  const btnFullAnalyze = document.getElementById('btnFullAnalyze');
  const btnLiveStream = document.getElementById('btnLiveStream');
  const liveStreamLabel = document.getElementById('liveStreamLabel');
  const btnVoiceCommand = document.getElementById('btnVoiceCommand');
  const voiceCommandLabel = document.getElementById('voiceCommandLabel');
  const btnSosAlert = document.getElementById('btnSosAlert');

  const respeakBtn = document.getElementById('respeakBtn');
  const stopAudioBtn = document.getElementById('stopAudioBtn');
  const historyList = document.getElementById('historyList');
  const clearHistoryBtn = document.getElementById('clearHistoryBtn');

  const serverUrlInput = document.getElementById('serverUrlInput');
  const speechRateRange = document.getElementById('speechRateRange');
  const speechRateVal = document.getElementById('speechRateVal');
  const speechPitchRange = document.getElementById('speechPitchRange');
  const speechPitchVal = document.getElementById('speechPitchVal');
  const voiceSelect = document.getElementById('voiceSelect');
  const testVoiceBtn = document.getElementById('testVoiceBtn');
  const voiceStatusText = document.getElementById('voiceStatusText');
  const languageSelect = document.getElementById('languageSelect');
  const sonarToggle = document.getElementById('sonarToggle');
  const readModeSelect = document.getElementById('readModeSelect');
  const familyNameInput = document.getElementById('familyNameInput');
  const familyPhoneInput = document.getElementById('familyPhoneInput');
  const hapticToggle = document.getElementById('hapticToggle');
  const sensitivitySelect = document.getElementById('sensitivitySelect');

  // Load Saved Settings from localStorage (supports ?backend=https://... and /app/ same-origin)
  const urlParams = new URLSearchParams(window.location.search);
  const queryBackend = (urlParams.get('backend') || '').trim().replace(/\/+$/, '');
  const isHostedAppMount = window.location.pathname.startsWith('/app');
  const isLocalHost = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
  const defaultOriginUrl = isHostedAppMount ? window.location.origin : serverUrlInput.value.trim();
  const savedServerUrl = (localStorage.getItem('saathi_server_url') || '').trim().replace(/\/+$/, '');
  const isStaleLocalUrl = savedServerUrl && /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/i.test(savedServerUrl);

  let backendUrl = defaultOriginUrl;
  if (/^https?:\/\//i.test(queryBackend)) {
    backendUrl = queryBackend;
    localStorage.setItem('saathi_server_url', backendUrl);
  } else if (isHostedAppMount && !isLocalHost && isStaleLocalUrl) {
    backendUrl = window.location.origin;
  } else if (savedServerUrl) {
    backendUrl = savedServerUrl;
  }
  let speechRate = parseFloat(localStorage.getItem('saathi_speech_rate') || speechRateRange.value);
  let speechPitch = parseFloat(localStorage.getItem('saathi_speech_pitch') || speechPitchRange.value);
  let selectedVoiceURI = localStorage.getItem('saathi_voice_uri_v2') || '';
  let availableVoices = [];
  let currentAudio = null;
  let currentAudioUrl = null;
  let ttsAbortController = null;
  const NEURAL_VOICES = [
    { id: 'en-US-EmmaMultilingualNeural', label: 'AI Emma — Warm & Natural (US)' },
    { id: 'en-US-AvaMultilingualNeural', label: 'AI Ava — Conversational & Expressive (US)' },
    { id: 'en-US-AndrewMultilingualNeural', label: 'AI Andrew — Calm & Natural (US)' },
    { id: 'en-US-AriaNeural', label: 'AI Aria — Expressive & Clear (US)' },
    { id: 'en-US-JennyNeural', label: 'AI Jenny — Friendly Assistant (US)' },
    { id: 'en-GB-SoniaNeural', label: 'AI Sonia — Natural British (UK)' },
    { id: 'en-IN-NeerjaNeural', label: 'AI Neerja — Natural Indian English' },
    { id: 'en-IN-PrabhatNeural', label: 'AI Prabhat — Natural Indian English (Male)' },
    { id: 'hi-IN-SwaraNeural', label: 'AI Swara — Natural Hindi (हिन्दी)' },
    { id: 'hi-IN-MadhurNeural', label: 'AI Madhur — Natural Hindi Male (हिन्दी)' }
  ];
  let appLanguage = localStorage.getItem('saathi_language') || 'en';
  let sonarEnabled = localStorage.getItem('saathi_sonar') !== 'false';
  let readingMode = localStorage.getItem('saathi_read_mode') || 'general';
  let familyName = localStorage.getItem('saathi_family_name') || 'Family';
  let familyPhone = localStorage.getItem('saathi_family_phone') || '';
  let audioCtx = null;
  let lastSonarTime = 0;
  let hapticsEnabled = localStorage.getItem('saathi_haptics') !== 'false';
  let obstacleSensitivity = parseFloat(localStorage.getItem('saathi_sensitivity') || sensitivitySelect.value);

  serverUrlInput.value = backendUrl;
  speechRateRange.value = speechRate;
  speechRateVal.textContent = `${speechRate.toFixed(1)}x`;
  speechPitchRange.value = speechPitch;
  speechPitchVal.textContent = `${speechPitch.toFixed(1)}`;
  if (languageSelect) languageSelect.value = appLanguage;
  if (sonarToggle) sonarToggle.checked = sonarEnabled;
  if (readModeSelect) readModeSelect.value = readingMode;
  if (familyNameInput) familyNameInput.value = familyName;
  if (familyPhoneInput) familyPhoneInput.value = familyPhone;
  hapticToggle.checked = hapticsEnabled;
  sensitivitySelect.value = obstacleSensitivity;

  // State Variables
  let lastSpokenText = "Welcome to Saathi Web. Say Describe, Detect Obstacles, or Read Text hands-free, or click any button below.";
  let lastSpokenSequence = null;
  let lastHazardWarning = "";
  let isLiveStreaming = false;
  let wsChannel = null;
  let streamInterval = null;
  let reconnectTimer = null;
  let reconnectAttempts = 0;
  const maxReconnectAttempts = 5;

  let speechRecognition = null;
  let isListeningVoice = false;
  let handsFreeVoice = localStorage.getItem('saathi_hands_free') !== 'false';
  let isSpeakingNow = false;
  let suppressVoiceRestart = false;
  let voiceRestartTimer = null;
  let speechCommitTimer = null;
  let committedResultIndex = 0;
  let pendingTranscript = '';
  let lastTapTime = 0;
  let lastDetectedObjects = [];
  let speechSessionId = 0;
  let isSpeakingSequence = false;
  let sequencePauseTimer = null;
  let scanHistory = JSON.parse(localStorage.getItem('saathi_scan_history') || '[]');

  // First-Run Audio Tutorial & Safety Onboarding
  function checkFirstRunTutorial() {
    const hasSeenTutorial = localStorage.getItem('saathi_tutorial_seen');
    if (!hasSeenTutorial) {
      setTimeout(() => {
        playFirstRunTutorial();
      }, 1000);
    }
  }

  function playFirstRunTutorial() {
    const tutorialText = (
      "Welcome to Saathi Web Vision Assistant. Safety Notice: This application assists your perception but must not replace a white cane, guide dog, or human guidance. " +
      "To describe your surroundings, click Describe Scene or press V for voice commands. " +
      "Press R or Spacebar to re-speak any announcement aloud. Press Escape to stop speech."
    );
    speak(tutorialText, true);
    localStorage.setItem('saathi_tutorial_seen', 'true');
  }

  const overlayCanvas = document.getElementById('overlayCanvas');
  let overlayClearTimer = null;

  function drawOverlayDetections(objects = []) {
    if (!overlayCanvas || !webcam) return;
    const ctx = overlayCanvas.getContext('2d');
    overlayCanvas.width = webcam.clientWidth || 640;
    overlayCanvas.height = webcam.clientHeight || 480;
    ctx.clearRect(0, 0, overlayCanvas.width, overlayCanvas.height);

    if (!objects || objects.length === 0) return;

    const scaleX = overlayCanvas.width / (canvas.width || 640);
    const scaleY = overlayCanvas.height / (canvas.height || 480);

    objects.forEach(obj => {
      if (!obj.bbox) return;
      const [xmin, ymin, xmax, ymax] = obj.bbox;
      const x = xmin * scaleX;
      const y = ymin * scaleY;
      const w = (xmax - xmin) * scaleX;
      const h = (ymax - ymin) * scaleY;

      const isHazard = obj.is_obstacle || obj.distance_hint === 'very close';
      ctx.strokeStyle = isHazard ? '#FF1744' : '#FFD600';
      ctx.lineWidth = 4;
      ctx.strokeRect(x, y, w, h);

      const distStr = typeof obj.distance_meters === 'number'
        ? `${obj.distance_meters.toFixed(1)}m`
        : (obj.distance_hint || '');
      const labelText = distStr
        ? `${obj.label} · ${distStr} [${obj.position}]`
        : `${obj.label} [${obj.position}]`;
      ctx.font = 'bold 16px Outfit, sans-serif';
      const textMetrics = ctx.measureText(labelText);
      const textWidth = textMetrics.width + 12;
      const textHeight = 24;

      ctx.fillStyle = isHazard ? '#FF1744' : '#FFD600';
      ctx.fillRect(x, Math.max(0, y - textHeight), textWidth, textHeight);

      ctx.fillStyle = '#000000';
      ctx.fillText(labelText, x + 6, Math.max(16, y - 6));
    });

    if (overlayClearTimer) clearTimeout(overlayClearTimer);
    overlayClearTimer = setTimeout(() => {
      ctx.clearRect(0, 0, overlayCanvas.width, overlayCanvas.height);
    }, 2500);
  }

  function renderDetectedObjects(objects = []) {
    if (!distanceGrid || !nearestDistanceBadge) return;
    distanceGrid.innerHTML = '';

    if (!objects || objects.length === 0) {
      lastDetectedObjects = [];
      nearestDistanceBadge.className = 'nearest-badge';
      nearestDistanceBadge.textContent = 'No objects measured';
      const emptyMsg = document.createElement('p');
      emptyMsg.className = 'empty-distance';
      emptyMsg.textContent = 'No objects detected in this scan.';
      distanceGrid.appendChild(emptyMsg);
      return;
    }

    // Sort closest-first when numeric distances are available
    const sorted = [...objects].sort((a, b) => {
      const da = typeof a.distance_meters === 'number' ? a.distance_meters : 999;
      const db = typeof b.distance_meters === 'number' ? b.distance_meters : 999;
      return da - db;
    });
    lastDetectedObjects = sorted;

    const closest = sorted[0];
    const closestName = closest.label
      ? closest.label.charAt(0).toUpperCase() + closest.label.slice(1)
      : 'Object';
    const closestDist = typeof closest.distance_meters === 'number'
      ? `${closest.distance_meters.toFixed(1)} m`
      : (closest.distance_hint || 'unknown');
    nearestDistanceBadge.className = closest.distance_hint === 'very close'
      ? 'nearest-badge danger'
      : 'nearest-badge active';
    nearestDistanceBadge.textContent = `Nearest: ${closestName} — ${closestDist}`;

    sorted.forEach(obj => {
      const card = document.createElement('div');
      const hintClass = (obj.distance_hint || 'near').replace(/\s+/g, '-');
      card.className = `distance-item-card ${hintClass}${obj.approaching ? ' approaching' : ''}`;
      card.tabIndex = 0;
      card.setAttribute('role', 'button');

      const labelText = obj.label
        ? obj.label.charAt(0).toUpperCase() + obj.label.slice(1)
        : 'Object';
      const metersText = typeof obj.distance_meters === 'number'
        ? `${obj.distance_meters.toFixed(1)} m`
        : (obj.distance_hint || 'N/A');
      const spokenUnit = typeof obj.distance_meters === 'number'
        ? `${obj.distance_meters.toFixed(1)} ${obj.distance_meters.toFixed(1) === '1.0' ? 'meter' : 'meters'}`
        : (obj.distance_hint || 'unknown distance');
      const posText = obj.position || 'center';
      const hintText = obj.distance_hint || 'near';
      const appTag = obj.approaching ? ' · APPROACHING' : '';

      card.setAttribute('aria-label', `${labelText} is ${spokenUnit} away, ${hintText}, ${posText}${obj.approaching ? ', approaching' : ''}. Click to speak.`);

      const topRow = document.createElement('div');
      topRow.className = 'distance-item-top';

      const nameEl = document.createElement('span');
      nameEl.className = 'distance-item-label';
      nameEl.textContent = labelText;

      const distEl = document.createElement('span');
      distEl.className = 'distance-item-meters';
      distEl.textContent = metersText;

      topRow.appendChild(nameEl);
      topRow.appendChild(distEl);

      const metaEl = document.createElement('span');
      metaEl.className = 'distance-item-meta';
      metaEl.textContent = `Position: ${posText} · ${hintText}${appTag}`;

      card.appendChild(topRow);
      card.appendChild(metaEl);

      const speakSingle = () => {
        const posSpoken = posText === 'center' ? 'in center' : `on your ${posText}`;
        speak(`${labelText} is about ${spokenUnit} away ${posSpoken}.`, true);
      };
      card.addEventListener('click', speakSingle);
      card.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          e.stopPropagation();
          speakSingle();
        }
      });

      distanceGrid.appendChild(card);
    });
  }

  function renderSafePath(safePathText) {
    if (!safePathBanner) return;
    if (safePathText && safePathText.trim()) {
      safePathBanner.textContent = `🧭 ${safePathText.trim()}`;
    } else {
      safePathBanner.textContent = '🧭 Path guidance will appear here after scanning obstacles.';
    }
  }

  const OBJECT_NAMES_HI = {
    person: 'व्यक्ति', bicycle: 'साइकिल', car: 'कार', motorcycle: 'मोटरसाइकिल',
    bus: 'बस', train: 'ट्रेन', truck: 'ट्रक', bench: 'बेंच', cat: 'बिल्ली',
    dog: 'कुत्ता', door: 'दरवाज़ा', chair: 'कुर्सी', couch: 'सोफा',
    'potted plant': 'गमला', bed: 'बिस्तर', 'dining table': 'खाने की मेज़',
    table: 'मेज़', tv: 'टीवी', laptop: 'लैपटॉप', 'cell phone': 'मोबाइल फोन',
    bottle: 'बोतल', cup: 'कप', book: 'किताब', backpack: 'बैग',
    suitcase: 'सूटकेस', refrigerator: 'फ्रिज', 'trash can': 'कूड़ेदान'
  };

  function buildObjectSpeechItems(objects = []) {
    if (!objects || objects.length === 0) return [];
    const sorted = [...objects].sort((a, b) => {
      const da = typeof a.distance_meters === 'number' ? a.distance_meters : 999;
      const db = typeof b.distance_meters === 'number' ? b.distance_meters : 999;
      return da - db;
    });
    return sorted.slice(0, 5).map((obj, idx) => {
      const label = (obj.label || 'object');
      const distHint = obj.distance_hint || 'near';

      if (appLanguage === 'hi') {
        const hiLabel = OBJECT_NAMES_HI[label.toLowerCase()] || label;
        const posHi = obj.position === 'left' ? 'बाईं ओर' : (obj.position === 'right' ? 'दाईं ओर' : 'सीधे सामने');
        const hintHi = distHint === 'very close' ? 'बहुत पास' : (distHint === 'far' ? 'दूर' : 'पास');
        const appHi = obj.approaching ? 'पास आ रहा है, ' : '';
        let sentenceHi = `${appHi}${posHi} ${hiLabel} ${hintHi} है`;
        if (typeof obj.distance_meters === 'number') {
          sentenceHi += `, लगभग ${obj.distance_meters.toFixed(1)} मीटर दूर`;
        }
        return { text: `${sentenceHi}।`, cardIndex: idx, object: obj };
      }

      const capLabel = label.charAt(0).toUpperCase() + label.slice(1);
      const posStr = obj.position === 'center' ? 'in center' : `on your ${obj.position || 'center'}`;
      const prefix = obj.approaching ? 'Approaching ' : '';
      let sentence = `${prefix}${prefix ? label : capLabel} ${distHint} ${posStr}`;
      if (typeof obj.distance_meters === 'number') {
        const unit = obj.distance_meters.toFixed(1) === '1.0' ? 'meter' : 'meters';
        sentence += `, about ${obj.distance_meters.toFixed(1)} ${unit} away`;
      }
      return { text: `${sentence}.`, cardIndex: idx, object: obj };
    });
  }

  function highlightSpeakingCard(cardIndex = -1) {
    if (!distanceGrid) return;
    const cards = distanceGrid.querySelectorAll('.distance-item-card');
    cards.forEach((card, idx) => {
      if (idx === cardIndex) {
        card.classList.add('speaking');
      } else {
        card.classList.remove('speaking');
      }
    });
  }

  function speakAllDistances() {
    if (!lastDetectedObjects || lastDetectedObjects.length === 0) {
      speak("No object distances measured yet. Run Detect Obstacles or Full Analysis first.", true);
      return;
    }
    const items = buildObjectSpeechItems(lastDetectedObjects);
    speakSequence(items, true);
  }

  // Initialize WebCam Stream
  async function initWebcam() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false
      });
      webcam.srcObject = stream;
      webcam.muted = true;
      await webcam.play().catch(e => console.log("Webcam play auto policy:", e));
    } catch (err) {
      console.error("Webcam access error:", err);
      speak("Camera access error. Please grant webcam permissions in your browser.");
      resultText.textContent = "Camera access error. Please grant webcam permissions in your browser.";
    }
  }

  // Network Offline/Online Detection
  function checkNetworkStatus() {
    if (navigator.onLine) {
      offlineBadge.className = 'status-badge online';
      offlineText.textContent = 'Online';
    } else {
      offlineBadge.className = 'status-badge offline';
      offlineText.textContent = 'Offline';
      speak("No internet connection. Displaying your last cached scan results.", true);
    }
  }

  window.addEventListener('online', () => {
    checkNetworkStatus();
    speak("Internet connection restored.", true);
  });

  window.addEventListener('offline', () => {
    checkNetworkStatus();
  });

  // Health Check Backend
  async function checkHealth() {
    backendUrl = serverUrlInput.value.trim();
    localStorage.setItem('saathi_server_url', backendUrl);

    if (!navigator.onLine) {
      healthBadge.className = 'status-badge offline';
      healthText.textContent = 'Offline';
      return;
    }

    try {
      const response = await fetch(`${backendUrl}/health`, { signal: AbortSignal.timeout(3000) });
      if (response.ok) {
        const data = await response.json();
        healthBadge.className = 'status-badge online';
        healthText.textContent = `Online (${data.device.toUpperCase()})`;
      } else {
        throw new Error("Health check non-200");
      }
    } catch (err) {
      healthBadge.className = 'status-badge offline';
      healthText.textContent = 'Server Offline';
    }
  }

  // Web Speech API - Natural Humanistic Text to Speech (TTS)
  function scoreVoice(voice) {
    const name = (voice.name || '').toLowerCase();
    const lang = (voice.lang || '').toLowerCase();
    let score = 0;

    if (lang.startsWith('en-us') || lang.startsWith('en-gb') || lang.startsWith('en-in')) score += 120;
    else if (lang.startsWith('en')) score += 100;
    else return -1000;

    if (name.includes('natural') || name.includes('neural')) score += 90;
    if (name.includes('online')) score += 60;
    if (name.includes('google')) score += 50;
    if (name.includes('enhanced') || name.includes('premium') || name.includes('siri')) score += 45;

    const preferredNames = ['aria', 'jenny', 'ava', 'samantha', 'guy', 'andrew', 'emma', 'sonia', 'libby', 'neerja', 'daniel', 'karen', 'serena', 'brian'];
    if (preferredNames.some(p => name.includes(p))) score += 35;

    if (name.includes('espeak') || name.includes('david') || name.includes('mark') || name.includes('zira')) score -= 40;
    return score;
  }

  function populateVoiceList() {
    if (!('speechSynthesis' in window)) return;
    const voices = window.speechSynthesis.getVoices();
    if (!voices || voices.length === 0) return;

    availableVoices = [...voices].sort((a, b) => scoreVoice(b) - scoreVoice(a));

    if (voiceSelect) {
      const currentVal = selectedVoiceURI;
      voiceSelect.innerHTML = '<option value="">Auto (AI Neural Voice + Browser Fallback)</option>';

      const neuralGroup = document.createElement('optgroup');
      neuralGroup.label = '✨ Humanistic Neural AI Voices (Requires Backend)';
      NEURAL_VOICES.forEach(nv => {
        const opt = document.createElement('option');
        opt.value = `neural:${nv.id}`;
        opt.textContent = `★ ${nv.label}`;
        neuralGroup.appendChild(opt);
      });
      voiceSelect.appendChild(neuralGroup);

      const browserVoices = availableVoices.filter(v => (v.lang || '').toLowerCase().startsWith('en'));
      if (browserVoices.length > 0) {
        const browserGroup = document.createElement('optgroup');
        browserGroup.label = 'Browser Local Voices (Offline Fallback)';
        browserVoices.forEach(v => {
          const opt = document.createElement('option');
          opt.value = `browser:${v.voiceURI}`;
          const tag = /natural|neural|online|google/i.test(v.name) ? ' ★' : '';
          opt.textContent = `${v.name}${tag} (${v.lang})`;
          browserGroup.appendChild(opt);
        });
        voiceSelect.appendChild(browserGroup);
      }

      voiceSelect.value = currentVal;
    }
  }

  function getActiveBrowserVoice() {
    if (availableVoices.length === 0) {
      populateVoiceList();
    }
    if (selectedVoiceURI && selectedVoiceURI.startsWith('browser:')) {
      const targetUri = selectedVoiceURI.replace('browser:', '');
      const manual = availableVoices.find(v => v.voiceURI === targetUri);
      if (manual) return manual;
    }
    return availableVoices.find(v => scoreVoice(v) > 0) || availableVoices[0] || null;
  }

  function stopAllSpeech() {
    speechSessionId++;
    isSpeakingSequence = false;
    isSpeakingNow = false;
    if (sequencePauseTimer) {
      clearTimeout(sequencePauseTimer);
      sequencePauseTimer = null;
    }
    highlightSpeakingCard(-1);
    if (ttsAbortController) {
      ttsAbortController.abort();
      ttsAbortController = null;
    }
    if (currentAudio) {
      currentAudio.pause();
      currentAudio.currentTime = 0;
      currentAudio = null;
    }
    if (currentAudioUrl) {
      URL.revokeObjectURL(currentAudioUrl);
      currentAudioUrl = null;
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  }

  function setVoiceStatus(message) {
    if (voiceStatusText) {
      voiceStatusText.textContent = `Voice Engine: ${message}`;
    }
  }

  function speakWithBrowserTTS(spokenText, interrupt = true, sessionId = speechSessionId) {
    return new Promise((resolve) => {
      if (!('speechSynthesis' in window) || sessionId !== speechSessionId) {
        resolve();
        return;
      }
      if (interrupt) {
        window.speechSynthesis.cancel();
      }

      const chosenVoice = getActiveBrowserVoice();
      setVoiceStatus(`Browser Fallback (${chosenVoice ? chosenVoice.name : 'Default'})`);
      const sentences = spokenText
        .split(/(?<=[.!?])\s+/)
        .map(s => s.trim())
        .filter(Boolean);

      const chunks = sentences.length > 0 ? sentences : [spokenText];
      let idx = 0;

      const speakNextChunk = () => {
        if (sessionId !== speechSessionId || idx >= chunks.length) {
          resolve();
          return;
        }
        const utterance = new SpeechSynthesisUtterance(chunks[idx++]);
        if (chosenVoice && appLanguage !== 'hi') {
          utterance.voice = chosenVoice;
          utterance.lang = chosenVoice.lang || 'en-US';
        } else {
          utterance.lang = appLanguage === 'hi' ? 'hi-IN' : 'en-US';
        }
        utterance.rate = speechRate;
        utterance.pitch = speechPitch;
        utterance.onend = speakNextChunk;
        utterance.onerror = speakNextChunk;
        window.speechSynthesis.speak(utterance);
      };

      speakNextChunk();
    });
  }

  async function speakWithNeuralTTS(spokenText, voiceId, interrupt = true, sessionId = speechSessionId) {
    backendUrl = serverUrlInput.value.trim();
    if (!backendUrl || !navigator.onLine || sessionId !== speechSessionId) return false;

    if (!interrupt && currentAudio && !currentAudio.paused) {
      return true;
    }

    if (interrupt && !isSpeakingSequence) {
      if (ttsAbortController) ttsAbortController.abort();
      if (currentAudio) {
        currentAudio.pause();
        currentAudio.currentTime = 0;
        currentAudio = null;
      }
    }

    ttsAbortController = new AbortController();
    const controller = ttsAbortController;

    try {
      const response = await fetch(`${backendUrl}/api/tts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: spokenText,
          voice: voiceId || (appLanguage === 'hi' ? 'hi-IN-SwaraNeural' : 'en-US-EmmaMultilingualNeural'),
          rate: speechRate,
          pitch: speechPitch,
          lang: appLanguage
        }),
        signal: controller.signal
      });

      if (sessionId !== speechSessionId) return true;

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        const reason = errData.error || `HTTP ${response.status}`;
        console.warn('Neural TTS endpoint failed:', reason);
        setVoiceStatus(`Neural failed (${reason}) — using Browser Fallback`);
        return false;
      }

      const usedVoice = response.headers.get('X-TTS-Voice') || voiceId || 'en-US-EmmaMultilingualNeural';
      const audioBlob = await response.blob();
      if (!audioBlob || audioBlob.size === 0 || sessionId !== speechSessionId) {
        return sessionId !== speechSessionId;
      }

      const audioUrl = URL.createObjectURL(audioBlob);
      currentAudioUrl = audioUrl;
      const audio = new Audio(audioUrl);
      currentAudio = audio;

      await new Promise((resolve, reject) => {
        const cleanup = () => {
          if (currentAudioUrl === audioUrl) {
            URL.revokeObjectURL(audioUrl);
            currentAudioUrl = null;
          }
          if (currentAudio === audio) {
            currentAudio = null;
          }
        };
        audio.onended = () => {
          cleanup();
          resolve();
        };
        audio.onerror = () => {
          cleanup();
          resolve();
        };
        audio.play()
          .then(() => {
            setVoiceStatus(`✨ Neural AI (${usedVoice})`);
          })
          .catch((playErr) => {
            cleanup();
            reject(playErr);
          });
      });

      return true;
    } catch (err) {
      if (err.name === 'AbortError') return true;
      if (err.name === 'NotAllowedError') {
        setVoiceStatus('Click anywhere or press Test to enable Neural AI audio');
        return true;
      }
      console.warn('Neural TTS request error:', err);
      setVoiceStatus(`Backend unreachable (${err.message}) — using Browser Fallback`);
      return false;
    } finally {
      if (ttsAbortController === controller) {
        ttsAbortController = null;
      }
    }
  }

  function humanizeSpeechText(rawText) {
    let text = (rawText || '').trim();
    if (!text) return '';

    // Replace telegraphic prefixes with conversational phrasing
    text = text.replace(/\bWarning:\s*/gi, 'Heads up! ');
    text = text.replace(/\bText visible:\s*/gi, 'I can see text that says: ');
    text = text.replace(/\bin center\b/gi, 'straight ahead');

    // Add natural articles to obstacle sentences like "Chair very close on your left..."
    text = text.replace(
      /(^|[.!?]\s+)([A-Z][a-z]+(?:\s+[a-z]+)?)\s+(very close|near|far)\s+(on your (?:left|right)|straight ahead)/g,
      (match, prefix, obj, distHint, posPhrase) => {
        const lowerObj = obj.toLowerCase();
        const article = /^[aeiou]/i.test(lowerObj) ? 'an' : 'a';
        const lead = distHint === 'very close' ? `Careful, there is ${article}` : `There is ${article}`;
        return `${prefix}${lead} ${lowerObj} ${distHint} ${posPhrase}`;
      }
    );

    // Expand compact meter abbreviations if present (e.g. "1.2m" -> "1.2 meters")
    text = text.replace(/(\d+(?:\.\d+)?)\s*m\b/g, (_, num) => {
      return parseFloat(num) === 1 ? `${num} meter` : `${num} meters`;
    });

    return text;
  }

  async function speakSingle(text, sessionId) {
    if (!text || sessionId !== speechSessionId) return;
    const spokenText = humanizeSpeechText(text);
    const useNeural = !selectedVoiceURI || selectedVoiceURI.startsWith('neural:');

    if (useNeural) {
      const defaultNeural = appLanguage === 'hi' ? 'hi-IN-SwaraNeural' : 'en-US-EmmaMultilingualNeural';
      const neuralId = selectedVoiceURI.startsWith('neural:')
        ? selectedVoiceURI.replace('neural:', '')
        : defaultNeural;
      const played = await speakWithNeuralTTS(spokenText, neuralId, false, sessionId);
      if (played) return;
    }

    if (sessionId !== speechSessionId) return;
    await speakWithBrowserTTS(spokenText, false, sessionId);
  }

  function playListeningChime() {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      if (!audioCtx) audioCtx = new AudioCtx();
      if (audioCtx.state === 'suspended') {
        audioCtx.resume().catch(() => {});
      }
      const now = audioCtx.currentTime;
      const playTone = (freq, startOffset, dur) => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, now + startOffset);
        gain.gain.setValueAtTime(0.001, now + startOffset);
        gain.gain.exponentialRampToValueAtTime(0.06, now + startOffset + 0.015);
        gain.gain.exponentialRampToValueAtTime(0.001, now + startOffset + dur);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now + startOffset);
        osc.stop(now + startOffset + dur + 0.01);
      };
      playTone(520, 0, 0.07);
      playTone(680, 0.075, 0.08);
    } catch (e) {}
  }

  function updateVoiceButtonLabel() {
    if (!voiceCommandLabel) return;
    if (isListeningVoice) {
      voiceCommandLabel.textContent = appLanguage === 'hi' ? 'सुन रहा हूँ... (V)' : 'LISTENING... (V)';
    } else if (handsFreeVoice) {
      voiceCommandLabel.textContent = appLanguage === 'hi' ? 'हैंड्स-फ्री वॉइस: चालू (V)' : 'HANDS-FREE VOICE: ON (V)';
    } else {
      voiceCommandLabel.textContent = appLanguage === 'hi' ? 'हैंड्स-फ्री वॉइस: बंद (V)' : 'HANDS-FREE VOICE: OFF (V)';
    }
  }

  function pauseVoiceRecognition() {
    if (voiceRestartTimer) {
      clearTimeout(voiceRestartTimer);
      voiceRestartTimer = null;
    }
    if (speechCommitTimer) {
      clearTimeout(speechCommitTimer);
      speechCommitTimer = null;
    }
    pendingTranscript = '';
    suppressVoiceRestart = true;
    if (speechRecognition && isListeningVoice) {
      try {
        speechRecognition.abort();
      } catch (e) {}
    }
  }

  function resumeVoiceRecognition(delayMs = 450) {
    if (voiceRestartTimer) {
      clearTimeout(voiceRestartTimer);
      voiceRestartTimer = null;
    }
    suppressVoiceRestart = false;
    if (!handsFreeVoice || !speechRecognition || isSpeakingNow || isListeningVoice) {
      updateVoiceButtonLabel();
      return;
    }
    voiceRestartTimer = setTimeout(() => {
      voiceRestartTimer = null;
      if (!handsFreeVoice || !speechRecognition || isSpeakingNow || isListeningVoice || suppressVoiceRestart) return;
      try {
        speechRecognition.start();
      } catch (e) {}
    }, delayMs);
  }

  async function speak(text, interrupt = true) {
    if (!text) return;
    if (interrupt) {
      stopAllSpeech();
      lastSpokenSequence = null;
    }

    const sessionId = speechSessionId;
    lastSpokenText = text;
    srAnnouncement.textContent = text;
    isSpeakingNow = true;
    pauseVoiceRecognition();
    try {
      await speakSingle(text, sessionId);
    } finally {
      if (sessionId === speechSessionId) {
        isSpeakingNow = false;
        resumeVoiceRecognition(450);
      }
    }
  }

  async function speakSequence(items = [], interrupt = true) {
    if (!items || items.length === 0) return;
    if (!interrupt && isSpeakingSequence) return;

    if (interrupt) {
      stopAllSpeech();
    }

    const sessionId = speechSessionId;
    isSpeakingSequence = true;
    isSpeakingNow = true;
    pauseVoiceRecognition();
    lastSpokenSequence = items;
    lastSpokenText = items.map(i => i.text).join(' ');
    srAnnouncement.textContent = lastSpokenText;

    try {
      for (let i = 0; i < items.length; i++) {
        if (sessionId !== speechSessionId) break;
        const item = items[i];
        highlightSpeakingCard(typeof item.cardIndex === 'number' ? item.cardIndex : -1);
        if (item.object) {
          drawOverlayDetections([item.object]);
        }

        await speakSingle(item.text, sessionId);
        if (sessionId !== speechSessionId) break;

        if (i < items.length - 1) {
          await new Promise((resolve) => {
            sequencePauseTimer = setTimeout(() => {
              sequencePauseTimer = null;
              resolve();
            }, 350);
          });
        }
      }
    } finally {
      if (sessionId === speechSessionId) {
        isSpeakingSequence = false;
        isSpeakingNow = false;
        highlightSpeakingCard(-1);
        resumeVoiceRecognition(450);
      }
    }
  }

  if ('speechSynthesis' in window) {
    populateVoiceList();
    window.speechSynthesis.onvoiceschanged = populateVoiceList;
  }

  function respeakLast() {
    if (lastSpokenSequence && lastSpokenSequence.length > 0) {
      speakSequence(lastSpokenSequence, true);
    } else {
      speak(lastSpokenText, true);
    }
  }

  // Web Vibration Haptics & Offline Sonar Proximity Beeps
  function triggerHaptic(distanceHint) {
    if (!hapticsEnabled || !navigator.vibrate) return;
    try {
      if (distanceHint === 'very close') {
        navigator.vibrate([300, 100, 300]);
      } else if (distanceHint === 'near') {
        navigator.vibrate([150, 100, 150]);
      }
    } catch (e) {}
  }

  function playSonarBeep(distanceMeters) {
    if (!sonarEnabled || typeof distanceMeters !== 'number' || distanceMeters > 1.6) return;
    const now = Date.now();
    const minIntervalMs = distanceMeters < 0.8 ? 450 : 900;
    if (now - lastSonarTime < minIntervalMs) return;
    lastSonarTime = now;

    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      if (!audioCtx) audioCtx = new AudioCtx();
      if (audioCtx.state === 'suspended') {
        audioCtx.resume().catch(() => {});
      }

      const playPing = (delaySec, freqHz) => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freqHz, audioCtx.currentTime + delaySec);
        gain.gain.setValueAtTime(0.001, audioCtx.currentTime + delaySec);
        gain.gain.exponentialRampToValueAtTime(0.12, audioCtx.currentTime + delaySec + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + delaySec + 0.14);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(audioCtx.currentTime + delaySec);
        osc.stop(audioCtx.currentTime + delaySec + 0.15);
      };

      const baseFreq = distanceMeters < 0.8 ? 880 : 580;
      playPing(0, baseFreq);
      if (distanceMeters < 0.9) {
        playPing(0.16, baseFreq * 1.15);
      }
    } catch (e) {}
  }

  // Local History Persistence
  function saveToHistory(mode, spokenSummary, detailsJson = {}) {
    const newItem = {
      id: Date.now(),
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      mode: mode,
      spokenSummary: spokenSummary,
      detailsJson: detailsJson
    };

    scanHistory.unshift(newItem);
    if (scanHistory.length > 20) scanHistory.pop();
    localStorage.setItem('saathi_scan_history', JSON.stringify(scanHistory));
    renderHistoryList();
  }

  function renderHistoryList() {
    if (scanHistory.length === 0) {
      historyList.innerHTML = '<p class="empty-history">No scan history recorded yet.</p>';
      return;
    }

    historyList.innerHTML = scanHistory.map(item => `
      <div class="history-item" data-id="${item.id}" tabindex="0" role="button" aria-label="${item.mode} scan at ${item.timestamp}. ${item.spokenSummary}. Double click to re-speak.">
        <div class="history-item-details">
          <span class="history-item-tag">${item.mode.toUpperCase()}</span>
          <span class="history-item-text">${item.spokenSummary}</span>
          <span class="history-item-time">${item.timestamp}</span>
        </div>
        <div class="history-item-actions">
          <button class="btn-secondary delete-item-btn" data-id="${item.id}" aria-label="Delete this scan log item">🗑️</button>
        </div>
      </div>
    `).join('');

    document.querySelectorAll('.history-item').forEach(el => {
      el.addEventListener('click', (e) => {
        if (e.target.classList.contains('delete-item-btn')) return;
        const id = parseInt(el.getAttribute('data-id'));
        const found = scanHistory.find(i => i.id === id);
        if (found) {
          speak(`${found.mode} scan. ${found.spokenSummary}`, true);
        }
      });
    });

    document.querySelectorAll('.delete-item-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const id = parseInt(btn.getAttribute('data-id'));
        scanHistory = scanHistory.filter(i => i.id !== id);
        localStorage.setItem('saathi_scan_history', JSON.stringify(scanHistory));
        renderHistoryList();
        speak("Scan history item deleted.", true);
      });
    });
  }

  // Capture Canvas JPEG Blob (downscaling to max 1024px)
  function captureSnapshotBlob(maxSize = 1024) {
    return new Promise((resolve) => {
      let width = webcam.videoWidth || 640;
      let height = webcam.videoHeight || 480;

      if (width > maxSize || height > maxSize) {
        if (width > height) {
          height = Math.round((height * maxSize) / width);
          width = maxSize;
        } else {
          width = Math.round((width * maxSize) / height);
          height = maxSize;
        }
      }

      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(webcam, 0, 0, width, height);

      canvas.toBlob((blob) => resolve(blob), 'image/jpeg', 0.85);
    });
  }

  // REST API Scanner Function
  async function executeScan(endpoint, modeName) {
    if (!navigator.onLine) {
      speak("You are currently offline. Showing cached results.", true);
      if (scanHistory.length > 0) {
        const last = scanHistory[0];
        resultText.textContent = `[Offline Cached Result] ${last.spokenSummary}`;
        speak(`Offline cached result: ${last.spokenSummary}`, true);
      }
      return;
    }

    backendUrl = serverUrlInput.value.trim();
    speak(
      appLanguage === 'hi' ? 'जाँच की जा रही है, कृपया प्रतीक्षा करें।' : `Analyzing for ${modeName}, please wait.`,
      true
    );

    overlayText.textContent = `Analyzing ${modeName}...`;
    overlayBanner.style.display = 'flex';

    try {
      const blob = await captureSnapshotBlob(1024);
      const formData = new FormData();
      formData.append('file', blob, 'webcam_capture.jpg');

      let targetUrl = `${backendUrl}${endpoint}`;
      if (endpoint === '/api/detect-objects') {
        targetUrl += `?conf_threshold=${obstacleSensitivity}&lang=${encodeURIComponent(appLanguage)}`;
      } else if (endpoint === '/api/read-text') {
        targetUrl += `?mode=${encodeURIComponent(readingMode)}&lang=${encodeURIComponent(appLanguage)}`;
      } else {
        targetUrl += `?lang=${encodeURIComponent(appLanguage)}`;
      }

      const response = await fetch(targetUrl, {
        method: 'POST',
        body: formData
      });

      if (!response.ok) {
        const errJson = await response.json().catch(() => ({}));
        throw new Error(errJson.error || `HTTP ${response.status}`);
      }

      const data = await response.json();
      let responseText = "";

      if (endpoint === '/api/caption') {
        responseText = data.caption || "No description generated.";
        const objects = data.objects || [];
        drawOverlayDetections(objects);
        renderDetectedObjects(objects);
        renderSafePath('');
        resultText.textContent = responseText;
        speak(responseText, true);
      } else if (endpoint === '/api/detect-objects') {
        responseText = data.spoken_warning || "No obstacles detected.";
        const objects = data.objects || [];
        drawOverlayDetections(objects);
        renderDetectedObjects(objects);
        renderSafePath(data.safe_path || '');
        if (objects.length > 0) {
          triggerHaptic(objects[0].distance_hint);
          playSonarBeep(objects[0].distance_meters);
        }
        resultText.textContent = data.safe_path ? `${responseText} ${data.safe_path}` : responseText;
        const seq = buildObjectSpeechItems(objects);
        if (data.safe_path) {
          seq.push({ text: data.safe_path });
        }
        if (seq.length > 0) {
          speakSequence(seq, true);
        } else {
          speak(responseText, true);
        }
      } else if (endpoint === '/api/read-text') {
        responseText = data.summary || (data.text ? `Text reads: ${data.text}` : "No text found in scene.");
        renderDetectedObjects([]);
        renderSafePath('');
        resultText.textContent = responseText;
        speak(responseText, true);
      } else {
        responseText = data.spoken_summary || "Scene analysis complete.";
        const objects = data.detections || data.objects || [];
        drawOverlayDetections(objects);
        renderDetectedObjects(objects);
        renderSafePath(data.safe_path || '');
        if (objects.length > 0) {
          playSonarBeep(objects[0].distance_meters);
        }
        resultText.textContent = responseText;

        const seq = [];
        if (data.caption && data.caption.trim()) {
          const cap = data.caption.trim().replace(/\.$/, '');
          const prefix = (/^you are in\b/i.test(cap) || appLanguage === 'hi') ? '' : 'In front of you: ';
          seq.push({ text: `${prefix}${cap}.` });
        }
        seq.push(...buildObjectSpeechItems(objects));
        if (data.safe_path) {
          seq.push({ text: data.safe_path });
        }
        const blocksText = Array.isArray(data.blocks)
          ? data.blocks.map(b => b.text).filter(Boolean).join(' ')
          : '';
        if (blocksText) {
          seq.push({ text: `Text visible: ${blocksText}.` });
        }
        if (seq.length > 0) {
          speakSequence(seq, true);
        } else {
          speak(responseText, true);
        }
      }

      saveToHistory(modeName, responseText, data);

    } catch (err) {
      console.error(`Error during ${modeName} scan:`, err);
      const errMessage = `Error contacting server: ${err.message}`;
      resultText.textContent = errMessage;
      speak(errMessage, true);
    } finally {
      overlayBanner.style.display = 'none';
    }
  }

  async function executeAskQuestion(rawQuestion) {
    const question = (rawQuestion || '').trim();
    if (!question) {
      speak("Please enter or say a question about what is in front of you.", true);
      return;
    }

    backendUrl = serverUrlInput.value.trim();
    speak("Checking the scene to answer your question.", true);
    overlayText.textContent = "Thinking...";
    overlayBanner.style.display = 'flex';

    try {
      const blob = await captureSnapshotBlob(1024);
      const formData = new FormData();
      formData.append('file', blob, 'webcam_ask.jpg');
      formData.append('question', question);

      const response = await fetch(`${backendUrl}/api/ask?lang=${encodeURIComponent(appLanguage)}`, {
        method: 'POST',
        body: formData
      });
      if (!response.ok) {
        const errJson = await response.json().catch(() => ({}));
        throw new Error(errJson.error || `HTTP ${response.status}`);
      }
      const data = await response.json();
      const answer = data.answer || "I could not answer that from the current view.";
      resultText.textContent = `Q: ${question}\nA: ${answer}`;
      speak(answer, true);
      saveToHistory('Ask Saathi', `${question} → ${answer}`, data);
    } catch (err) {
      const errMessage = `Error answering question: ${err.message}`;
      resultText.textContent = errMessage;
      speak(errMessage, true);
    } finally {
      overlayBanner.style.display = 'none';
    }
  }

  function getCurrentGpsPosition() {
    const requestFix = (highAccuracy, timeoutMs, maxAgeMs) => new Promise((resolve) => {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          const coords = { latitude: pos.coords.latitude, longitude: pos.coords.longitude };
          try {
            localStorage.setItem('saathi_last_coords', JSON.stringify(coords));
          } catch (e) {}
          resolve(coords);
        },
        () => resolve(null),
        { enableHighAccuracy: highAccuracy, timeout: timeoutMs, maximumAge: maxAgeMs }
      );
    });

    if (!('geolocation' in navigator)) {
      return Promise.resolve(null);
    }

    // Try high accuracy briefly, then fall back to standard Wi-Fi/network positioning on laptops
    return requestFix(true, 3000, 60000).then((coords) => {
      if (coords) return coords;
      return requestFix(false, 5000, 300000);
    }).then((coords) => {
      if (coords) return coords;
      try {
        const cached = JSON.parse(localStorage.getItem('saathi_last_coords') || 'null');
        if (cached && typeof cached.latitude === 'number' && typeof cached.longitude === 'number') {
          return cached;
        }
      } catch (e) {}
      return null;
    });
  }

  async function sendWhatsAppAlert() {
    const phone = (familyPhoneInput ? familyPhoneInput.value : familyPhone).trim();
    const contact = (familyNameInput ? familyNameInput.value : familyName).trim() || 'Family';

    if (!phone) {
      const missingMsg = appLanguage === 'hi'
        ? 'कृपया पहले सेटिंग्स में परिवार के सदस्य का व्हाट्सएप नंबर दर्ज करें।'
        : 'Please enter your family member WhatsApp number in Settings first.';
      resultText.textContent = missingMsg;
      speak(missingMsg, true);
      const settingsEl = document.getElementById('settingsSection');
      if (settingsEl) settingsEl.scrollIntoView({ behavior: 'smooth' });
      if (familyPhoneInput) familyPhoneInput.focus();
      return;
    }

    speak(
      appLanguage === 'hi'
        ? 'आपकी लोकेशन और आस-पास की जानकारी के साथ व्हाट्सएप अलर्ट तैयार किया जा रहा है।'
        : 'Preparing WhatsApp alert with your live location and surroundings.',
      true
    );

    const coords = await getCurrentGpsPosition();
    const summaryText = (resultText && resultText.textContent) || lastSpokenText || '';
    backendUrl = serverUrlInput.value.trim();

    try {
      const formData = new FormData();
      formData.append('phone', phone);
      formData.append('contact_name', contact);
      formData.append('summary', summaryText);
      if (coords) {
        formData.append('latitude', String(coords.latitude));
        formData.append('longitude', String(coords.longitude));
      }

      const blob = await captureSnapshotBlob(640).catch(() => null);
      if (blob) {
        formData.append('file', blob, 'sos_snapshot.jpg');
      }

      const response = await fetch(`${backendUrl}/api/sos?lang=${encodeURIComponent(appLanguage)}`, {
        method: 'POST',
        body: formData
      });

      if (!response.ok) {
        const errJson = await response.json().catch(() => ({}));
        throw new Error(errJson.error || `HTTP ${response.status}`);
      }

      const data = await response.json();
      if (data.status === 'sent') {
        const sentMsg = appLanguage === 'hi'
          ? `${contact} को व्हाट्सएप अलर्ट भेज दिया गया है।`
          : `WhatsApp emergency alert sent automatically to ${contact}.`;
        resultText.textContent = sentMsg;
        speak(sentMsg, true);
      } else if (data.status === 'sending') {
        const sendingMsg = appLanguage === 'hi'
          ? `व्हाट्सएप खोला जा रहा है और ${contact} को अलर्ट अपने आप भेजा जा रहा है।`
          : `Opening WhatsApp and automatically sending the alert to ${contact}.`;
        resultText.textContent = sendingMsg;
        speak(sendingMsg, true);
      } else if (data.whatsapp_url) {
        const openMsg = appLanguage === 'hi'
          ? `${contact} को अलर्ट भेजने के लिए व्हाट्सएप खोला जा रहा है।`
          : `Opening WhatsApp to send emergency alert to ${contact}.`;
        resultText.innerHTML = '';
        const txt = document.createElement('span');
        txt.textContent = `${openMsg} `;
        const link = document.createElement('a');
        link.href = data.whatsapp_url;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        link.textContent = 'Open WhatsApp Alert';
        link.style.color = '#FFD600';
        link.style.textDecoration = 'underline';
        resultText.appendChild(txt);
        resultText.appendChild(link);

        speak(openMsg, true);
        window.open(data.whatsapp_url, '_blank', 'noopener,noreferrer');
      }

      saveToHistory('WhatsApp SOS', `Alert for ${contact}: ${data.status}`, data);
    } catch (err) {
      // Offline / backend fallback: still build wa.me URL directly in browser
      const digits = phone.replace(/\D/g, '');
      const locLine = coords
        ? `Location: https://maps.google.com/?q=${coords.latitude.toFixed(6)},${coords.longitude.toFixed(6)}`
        : 'Location unavailable';
      const fallbackBody = `SAATHI EMERGENCY ALERT for ${contact}\n${summaryText}\n${locLine}`;
      const fallbackUrl = `https://wa.me/${digits}?text=${encodeURIComponent(fallbackBody)}`;
      window.open(fallbackUrl, '_blank', 'noopener,noreferrer');
      const warnMsg = appLanguage === 'hi'
        ? `व्हाट्सएप खोला जा रहा है (${err.message})।`
        : `Opening WhatsApp alert directly.`;
      resultText.textContent = warnMsg;
      speak(warnMsg, true);
    }
  }

  // Live Stream WebSocket Scanner
  function toggleLiveStream() {
    if (isLiveStreaming) {
      stopLiveStream("Live stream stopped.");
    } else {
      reconnectAttempts = 0;
      startLiveStream();
    }
  }

  function startLiveStream() {
    backendUrl = serverUrlInput.value.trim();
    const wsUrl = `${backendUrl.replace(/^http/, 'ws')}/ws/live-stream?lang=${encodeURIComponent(appLanguage)}`;

    try {
      wsChannel = new WebSocket(wsUrl);

      wsChannel.onopen = () => {
        isLiveStreaming = true;
        reconnectAttempts = 0;
        btnLiveStream.classList.add('active');
        liveStreamLabel.textContent = "STOP LIVE STREAM";
        speak("Live stream hazard scanner connected.", true);

        streamInterval = setInterval(async () => {
          if (wsChannel && wsChannel.readyState === WebSocket.OPEN) {
            const blob = await captureSnapshotBlob(480);
            wsChannel.send(blob);
          }
        }, 500);
      };

      wsChannel.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          const warning = data.spoken_warning || "";
          const objects = data.objects || [];

          drawOverlayDetections(objects);
          renderDetectedObjects(objects);
          renderSafePath(data.safe_path || '');

          if (objects.length > 0) {
            triggerHaptic(objects[0].distance_hint);
            const closestDist = Math.min(...objects.map(o => typeof o.distance_meters === 'number' ? o.distance_meters : 99));
            playSonarBeep(closestDist);
          }

          if (warning && warning !== lastHazardWarning && warning !== "No obstacles detected." && warning !== "कोई बाधा नहीं मिली।") {
            lastHazardWarning = warning;
            resultText.textContent = `[Live Stream Alert] ${warning}`;
            const seq = buildObjectSpeechItems(objects);
            if (data.safe_path) seq.push({ text: data.safe_path });
            if (seq.length > 0) {
              speakSequence(seq, false);
            } else {
              speak(warning, false);
            }
          }
        } catch (e) {}
      };

      wsChannel.onerror = () => handleWSDisconnect("Live stream connection error.");
      wsChannel.onclose = () => handleWSDisconnect("Live stream disconnected.");

    } catch (err) {
      handleWSDisconnect("Could not open WebSocket live stream.");
    }
  }

  function handleWSDisconnect(errorMsg) {
    if (streamInterval) clearInterval(streamInterval);
    if (wsChannel) wsChannel.close();

    wsChannel = null;
    streamInterval = null;

    if (isLiveStreaming && reconnectAttempts < maxReconnectAttempts) {
      reconnectAttempts++;
      const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), 8000);
      speak(`Connection lost. Retrying live stream in ${Math.round(delay/1000)} seconds.`, true);

      reconnectTimer = setTimeout(() => {
        if (isLiveStreaming) startLiveStream();
      }, delay);
    } else {
      stopLiveStream(errorMsg);
    }
  }

  function stopLiveStream(noticeMsg = "Live stream stopped.") {
    if (streamInterval) clearInterval(streamInterval);
    if (reconnectTimer) clearTimeout(reconnectTimer);
    if (wsChannel) wsChannel.close();

    wsChannel = null;
    streamInterval = null;
    reconnectTimer = null;
    isLiveStreaming = false;
    lastHazardWarning = "";

    btnLiveStream.classList.remove('active');
    liveStreamLabel.textContent = "START LIVE STREAM";
    if (noticeMsg) speak(noticeMsg, true);
  }

  // Web Speech API - Speech Recognition (Hands-Free Voice Control for Visually Impaired Users)
  function switchLanguage(newLang) {
    appLanguage = newLang === 'hi' ? 'hi' : 'en';
    localStorage.setItem('saathi_language', appLanguage);
    if (languageSelect) languageSelect.value = appLanguage;
    if (appLanguage === 'hi') {
      if (!selectedVoiceURI || !selectedVoiceURI.includes('hi-IN')) {
        selectedVoiceURI = 'neural:hi-IN-SwaraNeural';
        localStorage.setItem('saathi_voice_uri_v2', selectedVoiceURI);
        if (voiceSelect) voiceSelect.value = selectedVoiceURI;
      }
    } else if (selectedVoiceURI.includes('hi-IN')) {
      selectedVoiceURI = '';
      localStorage.setItem('saathi_voice_uri_v2', selectedVoiceURI);
      if (voiceSelect) voiceSelect.value = '';
    }
    if (speechRecognition) {
      speechRecognition.lang = appLanguage === 'hi' ? 'hi-IN' : 'en-US';
    }
    updateVoiceButtonLabel();
    speak(appLanguage === 'hi' ? 'भाषा हिन्दी पर सेट हो गई है।' : 'Language set to English.', true);
  }

  function speakVoiceCommandList() {
    const helpMsg = appLanguage === 'hi'
      ? 'आप बोल सकते हैं: माहौल बताओ, बाधा देखो, पाठ पढ़ो, दवा पढ़ो, नोट पढ़ो, पूरा विश्लेषण, लाइव शुरू, दूरी बताओ, दोबारा बोलो, चुप रहो, अंग्रेजी बोलो, या परिवार को मदद अलर्ट भेजो।'
      : 'Hands-free commands you can say anytime: Describe scene, Detect obstacles, Read text, Read medicine, Read currency, Full analysis, Start live stream, Stop stream, How far, Repeat, Stop, Switch to Hindi, Faster, Slower, Sonar on or off, or Emergency alert family.';
    speak(helpMsg, true);
  }

  function initVoiceCommands() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      btnVoiceCommand.style.display = 'none';
      return;
    }

    speechRecognition = new SpeechRecognition();
    speechRecognition.continuous = true;
    speechRecognition.interimResults = true;
    speechRecognition.maxAlternatives = 1;
    speechRecognition.lang = appLanguage === 'hi' ? 'hi-IN' : 'en-US';
    updateVoiceButtonLabel();

    const handleVoiceCommand = (transcript) => {
      if (!transcript) return;
      console.log("Recognized Full Sentence:", transcript);

      // Pause/sleep hands-free mic
      if (
        transcript.includes("stop listening") ||
        transcript.includes("pause voice") ||
        transcript.includes("sleep mode") ||
        transcript.includes("सुनना बंद")
      ) {
        handsFreeVoice = false;
        localStorage.setItem('saathi_hands_free', 'false');
        updateVoiceButtonLabel();
        speak(appLanguage === 'hi' ? 'वॉइस सुनना बंद कर दिया गया है। दोबारा शुरू करने के लिए V दबाएँ।' : 'Hands-free listening paused. Press V or tap Voice Control to resume.', true);
        return;
      }

      // Emergency WhatsApp SOS
      if (
        transcript.includes("sos") ||
        transcript.includes("emergency") ||
        transcript.includes("alert family") ||
        transcript.includes("whatsapp") ||
        transcript.includes("help me") ||
        transcript.includes("मदद भेजो") ||
        transcript.includes("आपातकाल") ||
        transcript.includes("परिवार")
      ) {
        sendWhatsAppAlert();
        return;
      }

      // Set family emergency phone number by voice
      const phoneMatch = transcript.match(/(?:set|save)\s+(?:family|emergency)\s+(?:number|phone)\s+([+\d\s-]{7,20})/i);
      if (phoneMatch) {
        const digits = phoneMatch[1].replace(/\D/g, '');
        if (digits.length >= 7) {
          const formatted = digits.length === 10 ? `+91${digits}` : `+${digits}`;
          familyPhone = formatted;
          localStorage.setItem('saathi_family_phone', formatted);
          if (familyPhoneInput) familyPhoneInput.value = formatted;
          speak(`Emergency WhatsApp number saved as ${formatted.split('').join(' ')}.`, true);
          return;
        }
      }

      // Language switching
      if (transcript.includes("hindi") || transcript.includes("हिन्दी") || transcript.includes("हिंदी")) {
        switchLanguage('hi');
        return;
      }
      if (transcript.includes("english") || transcript.includes("अंग्रेजी") || transcript.includes("अंग्रेज़ी")) {
        switchLanguage('en');
        return;
      }

      // Focused Reading Modes
      if (transcript.includes("medicine") || transcript.includes("expiry") || transcript.includes("दवा")) {
        readingMode = 'medicine';
        if (readModeSelect) readModeSelect.value = 'medicine';
        localStorage.setItem('saathi_read_mode', 'medicine');
        executeScan('/api/read-text', 'Read Medicine');
      } else if (transcript.includes("currency") || transcript.includes("money") || transcript.includes("rupee") || transcript.includes("note") || transcript.includes("नोट") || transcript.includes("पैसे")) {
        readingMode = 'currency';
        if (readModeSelect) readModeSelect.value = 'currency';
        localStorage.setItem('saathi_read_mode', 'currency');
        executeScan('/api/read-text', 'Read Currency');
      } else if (transcript.includes("document") || transcript.includes("दस्तावेज़") || transcript.includes("कागज")) {
        readingMode = 'document';
        if (readModeSelect) readModeSelect.value = 'document';
        localStorage.setItem('saathi_read_mode', 'document');
        executeScan('/api/read-text', 'Read Document');
      } else if (
        transcript.includes("describe") ||
        transcript.includes("scene") ||
        transcript.includes("environment") ||
        transcript.includes("front of me") ||
        transcript.includes("around me") ||
        transcript.includes("माहौल") ||
        transcript.includes("आसपास")
      ) {
        executeScan('/api/caption', 'Describe Scene');
      } else if (
        transcript.includes("obstacle") ||
        transcript.includes("hazard") ||
        transcript.includes("watch out") ||
        transcript.includes("बाधा") ||
        transcript.includes("खतरा")
      ) {
        executeScan('/api/detect-objects', 'Detect Obstacles');
      } else if (transcript.includes("read") || transcript.includes("text") || transcript.includes("sign") || transcript.includes("पढ़ो") || transcript.includes("लिखा")) {
        readingMode = 'general';
        if (readModeSelect) readModeSelect.value = 'general';
        executeScan('/api/read-text', 'Read Text');
      } else if (transcript.includes("analyze") || transcript.includes("all") || transcript.includes("full") || transcript.includes("पूरा") || transcript.includes("सब बताओ")) {
        executeScan('/api/analyze', 'Full Scene Analysis');
      } else if (transcript.includes("start stream") || transcript.includes("live stream") || transcript.includes("लाइव शुरू")) {
        if (!isLiveStreaming) startLiveStream();
      } else if (transcript.includes("stop stream") || transcript.includes("stop live") || transcript.includes("लाइव बंद")) {
        if (isLiveStreaming) stopLiveStream();
      } else if (transcript.includes("stop") || transcript.includes("cancel") || transcript.includes("quiet") || transcript.includes("silence") || transcript.includes("चुप") || transcript.includes("रुको")) {
        stopAllSpeech();
        if (isLiveStreaming) stopLiveStream();
      } else if (transcript.includes("command") || transcript.includes("tutorial") || transcript.includes("help") || transcript.includes("मदद")) {
        speakVoiceCommandList();
      } else if (transcript.includes("distance") || transcript.includes("how far") || transcript.includes("दूरी")) {
        speakAllDistances();
      } else if (transcript.includes("repeat") || transcript.includes("again") || transcript.includes("दोबारा")) {
        respeakLast();
      } else if (transcript.includes("last scan") || transcript.includes("history") || transcript.includes("इतिहास")) {
        if (transcript.includes("clear")) {
          scanHistory = [];
          localStorage.removeItem('saathi_scan_history');
          renderHistoryList();
          speak("Scan history cleared.", true);
        } else if (scanHistory.length > 0) {
          speak(`Latest scan: ${scanHistory[0].spokenSummary}`, true);
        } else {
          speak("No scan history recorded yet.", true);
        }
      } else if (transcript.includes("sonar on") || transcript.includes("enable sonar")) {
        sonarEnabled = true;
        localStorage.setItem('saathi_sonar', 'true');
        if (sonarToggle) sonarToggle.checked = true;
        playSonarBeep(0.9);
        speak("Sonar proximity beeps enabled.", true);
      } else if (transcript.includes("sonar off") || transcript.includes("disable sonar")) {
        sonarEnabled = false;
        localStorage.setItem('saathi_sonar', 'false');
        if (sonarToggle) sonarToggle.checked = false;
        speak("Sonar proximity beeps disabled.", true);
      } else if (transcript.includes("vibration on") || transcript.includes("haptics on")) {
        hapticsEnabled = true;
        localStorage.setItem('saathi_haptics', 'true');
        if (hapticToggle) hapticToggle.checked = true;
        speak("Vibration haptics enabled.", true);
      } else if (transcript.includes("vibration off") || transcript.includes("haptics off")) {
        hapticsEnabled = false;
        localStorage.setItem('saathi_haptics', 'false');
        if (hapticToggle) hapticToggle.checked = false;
        speak("Vibration haptics disabled.", true);
      } else if (transcript.includes("light mode") || transcript.includes("light theme")) {
        document.body.classList.add('light-theme');
        speak("Light high contrast theme enabled.", true);
      } else if (transcript.includes("dark mode") || transcript.includes("dark theme")) {
        document.body.classList.remove('light-theme');
        speak("Dark high contrast theme enabled.", true);
      } else if (transcript.includes("high sensitivity")) {
        obstacleSensitivity = 0.15;
        localStorage.setItem('saathi_sensitivity', '0.15');
        if (sensitivitySelect) sensitivitySelect.value = '0.15';
        speak("Obstacle sensitivity set to high.", true);
      } else if (transcript.includes("medium sensitivity")) {
        obstacleSensitivity = 0.25;
        localStorage.setItem('saathi_sensitivity', '0.25');
        if (sensitivitySelect) sensitivitySelect.value = '0.25';
        speak("Obstacle sensitivity set to medium.", true);
      } else if (transcript.includes("low sensitivity")) {
        obstacleSensitivity = 0.40;
        localStorage.setItem('saathi_sensitivity', '0.40');
        if (sensitivitySelect) sensitivitySelect.value = '0.40';
        speak("Obstacle sensitivity set to low.", true);
      } else if (transcript.includes("faster") || transcript.includes("तेज़")) {
        speechRate = Math.min(2.0, speechRate + 0.2);
        speechRateRange.value = speechRate.toFixed(1);
        speechRateVal.textContent = `${speechRate.toFixed(1)}x`;
        localStorage.setItem('saathi_speech_rate', speechRate);
        speak(`Speech speed increased to ${speechRate.toFixed(1)} times.`, true);
      } else if (transcript.includes("slower") || transcript.includes("धीरे")) {
        speechRate = Math.max(0.5, speechRate - 0.2);
        speechRateRange.value = speechRate.toFixed(1);
        speechRateVal.textContent = `${speechRate.toFixed(1)}x`;
        localStorage.setItem('saathi_speech_rate', speechRate);
        speak(`Speech speed decreased to ${speechRate.toFixed(1)} times.`, true);
      } else if (
        transcript.startsWith("what ") ||
        transcript.startsWith("where ") ||
        transcript.startsWith("is there") ||
        transcript.startsWith("how many") ||
        transcript.startsWith("can i") ||
        transcript.startsWith("which ") ||
        transcript.startsWith("who ") ||
        transcript.startsWith("ask ") ||
        transcript.includes("?")
      ) {
        const cleanQ = transcript.replace(/^ask\s+/, '');
        executeAskQuestion(cleanQ);
      } else {
        speak(
          appLanguage === 'hi'
            ? `समझ नहीं आया: ${transcript}। मदद के लिए बोलें: कमांड्स।`
            : `Command not recognized: ${transcript}. Say commands to hear available voice commands.`,
          true
        );
      }
    };

    speechRecognition.onstart = () => {
      isListeningVoice = true;
      committedResultIndex = 0;
      pendingTranscript = '';
      updateVoiceButtonLabel();
      playListeningChime();
    };

    speechRecognition.onresult = (event) => {
      let finalChunk = '';
      let interimChunk = '';
      for (let i = committedResultIndex; i < event.results.length; i++) {
        const piece = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalChunk += `${piece} `;
        } else {
          interimChunk += `${piece} `;
        }
      }

      const fullSentence = `${finalChunk} ${interimChunk}`.replace(/\s+/g, ' ').trim().toLowerCase();
      if (!fullSentence) return;

      pendingTranscript = fullSentence;
      if (voiceCommandLabel) {
        const preview = fullSentence.length > 26 ? `${fullSentence.slice(0, 26)}...` : fullSentence;
        voiceCommandLabel.textContent = `🎤 "${preview}"`;
      }

      if (speechCommitTimer) {
        clearTimeout(speechCommitTimer);
      }

      // Wait 1.2s after the user finishes speaking so the whole sentence is captured
      speechCommitTimer = setTimeout(() => {
        speechCommitTimer = null;
        const sentenceToRun = pendingTranscript;
        committedResultIndex = event.results.length;
        pendingTranscript = '';
        pauseVoiceRecognition();
        handleVoiceCommand(sentenceToRun);
      }, 1200);
    };

    speechRecognition.onend = () => {
      isListeningVoice = false;
      if (speechCommitTimer) {
        clearTimeout(speechCommitTimer);
        speechCommitTimer = null;
      }
      if (pendingTranscript && !suppressVoiceRestart) {
        const leftover = pendingTranscript;
        pendingTranscript = '';
        handleVoiceCommand(leftover);
        return;
      }
      updateVoiceButtonLabel();
      if (handsFreeVoice && !isSpeakingNow && !suppressVoiceRestart) {
        resumeVoiceRecognition(450);
      }
    };

    speechRecognition.onerror = (event) => {
      isListeningVoice = false;
      updateVoiceButtonLabel();
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        handsFreeVoice = false;
        localStorage.setItem('saathi_hands_free', 'false');
        updateVoiceButtonLabel();
        speak("Microphone permission was denied. Allow microphone access and press V for voice commands.", true);
      } else if (event.error !== 'no-speech' && event.error !== 'aborted') {
        console.warn("Speech recognition error:", event.error);
      }
    };
  }

  function toggleVoiceCommand() {
    if (!speechRecognition) return;
    if (handsFreeVoice) {
      handsFreeVoice = false;
      localStorage.setItem('saathi_hands_free', 'false');
      pauseVoiceRecognition();
      updateVoiceButtonLabel();
      speak(appLanguage === 'hi' ? 'हैंड्स-फ्री वॉइस कंट्रोल बंद।' : 'Hands-free voice control paused.', true);
    } else {
      handsFreeVoice = true;
      localStorage.setItem('saathi_hands_free', 'true');
      updateVoiceButtonLabel();
      speak(
        appLanguage === 'hi'
          ? 'हैंड्स-फ्री वॉइस कंट्रोल चालू है। अब आप बोलकर पूरा ऐप चला सकते हैं।'
          : 'Hands-free voice control active. Say Describe scene, Detect obstacles, Read text, Full analysis, or Help.',
        true
      );
    }
  }

  // Keyboard Hotkeys & Double-Tap Gestures
  window.addEventListener('keydown', (e) => {
    if (
      document.activeElement === serverUrlInput ||
      document.activeElement === familyNameInput ||
      document.activeElement === familyPhoneInput
    ) return;

    if (e.key === 'r' || e.key === 'R' || e.key === ' ') {
      e.preventDefault();
      respeakLast();
    } else if (e.key === 'v' || e.key === 'V' || e.key === 'm' || e.key === 'M') {
      e.preventDefault();
      toggleVoiceCommand();
    } else if (e.key === 'h' || e.key === 'H' || e.key === '?') {
      e.preventDefault();
      playFirstRunTutorial();
    } else if (e.key === 'Escape') {
      stopAllSpeech();
      stopLiveStream();
    }
  });

  document.body.addEventListener('touchend', (e) => {
    const currentTime = new Date().getTime();
    const tapLength = currentTime - lastTapTime;
    if (tapLength < 300 && tapLength > 0) {
      e.preventDefault();
      respeakLast();
    }
    lastTapTime = currentTime;
  });

  // Event Listeners for UI Actions
  btnDescribe.addEventListener('click', () => executeScan('/api/caption', 'Describe Scene'));
  btnObstacles.addEventListener('click', () => executeScan('/api/detect-objects', 'Detect Obstacles'));
  btnReadText.addEventListener('click', () => executeScan('/api/read-text', 'Read Text'));
  btnFullAnalyze.addEventListener('click', () => executeScan('/api/analyze', 'Full Scene Analysis'));
  btnLiveStream.addEventListener('click', toggleLiveStream);
  btnVoiceCommand.addEventListener('click', toggleVoiceCommand);
  if (btnSosAlert) btnSosAlert.addEventListener('click', sendWhatsAppAlert);

  if (familyNameInput) {
    familyNameInput.addEventListener('change', (e) => {
      familyName = e.target.value.trim() || 'Family';
      localStorage.setItem('saathi_family_name', familyName);
    });
  }

  if (familyPhoneInput) {
    familyPhoneInput.addEventListener('change', (e) => {
      familyPhone = e.target.value.trim();
      localStorage.setItem('saathi_family_phone', familyPhone);
    });
  }

  respeakBtn.addEventListener('click', respeakLast);
  stopAudioBtn.addEventListener('click', () => {
    stopAllSpeech();
    resumeVoiceRecognition(500);
  });
  if (speakDistancesBtn) speakDistancesBtn.addEventListener('click', speakAllDistances);

  clearHistoryBtn.addEventListener('click', () => {
    scanHistory = [];
    localStorage.removeItem('saathi_scan_history');
    renderHistoryList();
    speak("Scan history cleared.", true);
  });

  speechRateRange.addEventListener('input', (e) => {
    speechRate = parseFloat(e.target.value);
    speechRateVal.textContent = `${speechRate.toFixed(1)}x`;
    localStorage.setItem('saathi_speech_rate', speechRate);
  });

  speechPitchRange.addEventListener('input', (e) => {
    speechPitch = parseFloat(e.target.value);
    speechPitchVal.textContent = `${speechPitch.toFixed(1)}`;
    localStorage.setItem('saathi_speech_pitch', speechPitch);
  });

  if (voiceSelect) {
    voiceSelect.addEventListener('change', (e) => {
      selectedVoiceURI = e.target.value;
      localStorage.setItem('saathi_voice_uri_v2', selectedVoiceURI);
      speak("Hi, I am Saathi. This is how I sound now.", true);
    });
  }

  if (testVoiceBtn) {
    testVoiceBtn.addEventListener('click', () => {
      speak("Hi, I am Saathi. Careful, there is a chair very close on your left, about 0.9 meters away.", true);
    });
  }

  if (readModeSelect) {
    readModeSelect.addEventListener('change', (e) => {
      readingMode = e.target.value;
      localStorage.setItem('saathi_read_mode', readingMode);
      speak(`Reading mode set to ${readModeSelect.options[readModeSelect.selectedIndex].text}.`, true);
    });
  }

  if (languageSelect) {
    languageSelect.addEventListener('change', (e) => {
      switchLanguage(e.target.value);
    });
  }

  if (sonarToggle) {
    sonarToggle.addEventListener('change', (e) => {
      sonarEnabled = e.target.checked;
      localStorage.setItem('saathi_sonar', sonarEnabled);
      if (sonarEnabled) playSonarBeep(0.9);
      speak(sonarEnabled ? "Sonar proximity beeps enabled." : "Sonar proximity beeps disabled.", true);
    });
  }

  hapticToggle.addEventListener('change', (e) => {
    hapticsEnabled = e.target.checked;
    localStorage.setItem('saathi_haptics', hapticsEnabled);
    speak(hapticsEnabled ? "Vibration haptics enabled." : "Vibration haptics disabled.", true);
  });

  sensitivitySelect.addEventListener('change', (e) => {
    obstacleSensitivity = parseFloat(e.target.value);
    localStorage.setItem('saathi_sensitivity', obstacleSensitivity);
    speak(`Obstacle detection sensitivity updated to ${sensitivitySelect.options[sensitivitySelect.selectedIndex].text}.`, true);
  });

  themeToggleBtn.addEventListener('click', () => {
    document.body.classList.toggle('light-theme');
    const isLight = document.body.classList.contains('light-theme');
    speak(isLight ? "Light high contrast theme enabled." : "Dark high contrast theme enabled.");
  });

  serverUrlInput.addEventListener('change', checkHealth);

  // Initialize
  checkNetworkStatus();
  renderHistoryList();
  initWebcam();
  initVoiceCommands();
  checkHealth();
  checkFirstRunTutorial();
  setInterval(checkHealth, 10000);

  // Auto-activate hands-free voice loop on first interaction (or immediately if already allowed)
  const bootstrapHandsFree = () => {
    if (handsFreeVoice && !isSpeakingNow && !isListeningVoice) {
      resumeVoiceRecognition(300);
    }
  };
  document.addEventListener('pointerdown', bootstrapHandsFree, { once: true });
  document.addEventListener('keydown', bootstrapHandsFree, { once: true });
  setTimeout(bootstrapHandsFree, 1800);
});
