from typing import List, Dict
from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import BaseModel, Field
from app.core.logging import logger
from app.core.errors import AppException

router = APIRouter(prefix="/api", tags=["Text-to-Speech"])

DEFAULT_NEURAL_VOICE = "en-US-EmmaMultilingualNeural"

NEURAL_VOICES: List[Dict[str, str]] = [
    {"id": "en-US-EmmaMultilingualNeural", "label": "Emma — Warm & Natural (US)"},
    {"id": "en-US-AvaMultilingualNeural", "label": "Ava — Conversational & Expressive (US)"},
    {"id": "en-US-AndrewMultilingualNeural", "label": "Andrew — Calm & Natural (US)"},
    {"id": "en-US-AriaNeural", "label": "Aria — Expressive & Clear (US)"},
    {"id": "en-US-JennyNeural", "label": "Jenny — Friendly Assistant (US)"},
    {"id": "en-GB-SoniaNeural", "label": "Sonia — Natural British (UK)"},
    {"id": "en-IN-NeerjaNeural", "label": "Neerja — Natural Indian English"},
    {"id": "en-IN-PrabhatNeural", "label": "Prabhat — Natural Indian English (Male)"},
    {"id": "hi-IN-SwaraNeural", "label": "Swara — Natural Hindi (हिन्दी)"},
    {"id": "hi-IN-MadhurNeural", "label": "Madhur — Natural Hindi Male (हिन्दी)"},
]

VALID_NEURAL_VOICE_IDS = {v["id"] for v in NEURAL_VOICES}


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000, description="Text to synthesize into natural speech")
    voice: str = Field(DEFAULT_NEURAL_VOICE, description="Neural voice ID")
    rate: float = Field(1.0, ge=0.5, le=2.0, description="Playback speed multiplier (1.0 = normal)")
    pitch: float = Field(1.0, ge=0.5, le=1.5, description="Pitch multiplier (1.0 = natural)")
    lang: str = Field("en", description="Speech language ('en' or 'hi')")


def _format_rate(rate: float) -> str:
    pct = int(round((rate - 1.0) * 100))
    pct = max(-50, min(100, pct))
    return f"+{pct}%" if pct >= 0 else f"{pct}%"


def _format_pitch(pitch: float) -> str:
    hz = int(round((pitch - 1.0) * 50))
    hz = max(-50, min(50, hz))
    return f"+{hz}Hz" if hz >= 0 else f"{hz}Hz"


async def _synthesize_edge_tts(edge_tts_mod, text: str, voice_id: str, rate_str: str, pitch_str: str) -> bytes:
    communicate = edge_tts_mod.Communicate(
        text=text,
        voice=voice_id,
        rate=rate_str,
        pitch=pitch_str,
    )
    audio_chunks = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_chunks.append(chunk["data"])
    return b"".join(audio_chunks)


@router.get("/tts/voices")
async def list_neural_voices():
    """Returns curated list of humanistic neural TTS voices."""
    return {"voices": NEURAL_VOICES}


@router.post("/tts")
async def synthesize_speech(payload: TTSRequest):
    """
    POST /api/tts
    Synthesizes natural, human-like neural speech audio (MP3) using edge-tts.
    """
    try:
        import edge_tts
    except ImportError:
        raise AppException(
            message="edge-tts package is not installed on the backend.",
            code="TTS_DEPENDENCY_MISSING",
            status_code=503,
        )

    requested_voice = payload.voice if payload.voice in VALID_NEURAL_VOICE_IDS else DEFAULT_NEURAL_VOICE
    rate_str = _format_rate(payload.rate)
    pitch_str = _format_pitch(payload.pitch)
    clean_text = payload.text.strip()

    has_devanagari = any("\u0900" <= ch <= "\u097f" for ch in clean_text)
    if (payload.lang == "hi" or has_devanagari) and not requested_voice.startswith("hi-IN-"):
        requested_voice = "hi-IN-SwaraNeural"

    candidates = [requested_voice]
    fallback_list = ("hi-IN-SwaraNeural", "hi-IN-MadhurNeural") if (payload.lang == "hi" or has_devanagari) else (DEFAULT_NEURAL_VOICE, "en-US-AriaNeural")
    for fallback_voice in fallback_list:
        if fallback_voice not in candidates:
            candidates.append(fallback_voice)

    last_error = None
    for voice_id in candidates:
        try:
            audio_bytes = await _synthesize_edge_tts(edge_tts, clean_text, voice_id, rate_str, pitch_str)
            if audio_bytes:
                return Response(
                    content=audio_bytes,
                    media_type="audio/mpeg",
                    headers={
                        "Cache-Control": "no-store",
                        "X-TTS-Voice": voice_id,
                    },
                )
        except Exception as e:
            last_error = e
            logger.warning(f"Neural TTS synthesis failed for '{voice_id}': {e}")

    raise AppException(
        message=f"Neural TTS synthesis failed: {str(last_error)}",
        code="TTS_SYNTHESIS_FAILED",
        status_code=503,
    )
