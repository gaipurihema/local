"""
Sarvam AI Voice Integration (STT + TTS)
- STT: Saaras (https://api.sarvam.ai/speech-to-text)
- TTS: Bulbul (https://api.sarvam.ai/text-to-speech)
Supports Telugu (te-IN), Hindi, Tamil, Kannada, Malayalam, Bengali, Marathi, and English (en-IN).
"""
from __future__ import annotations

import base64
import os
import re
from typing import Any

import requests

SARVAM_BASE = "https://api.sarvam.ai"

SUPPORTED_SPEECH_LANGS = {
    "te": "te-IN",
    "hi": "hi-IN",
    "ta": "ta-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
    "bn": "bn-IN",
    "mr": "mr-IN",
    "en": "en-IN",
    "te-IN": "te-IN",
    "hi-IN": "hi-IN",
    "ta-IN": "ta-IN",
    "kn-IN": "kn-IN",
    "ml-IN": "ml-IN",
    "bn-IN": "bn-IN",
    "mr-IN": "mr-IN",
    "en-IN": "en-IN",
}


def is_configured() -> bool:
    return bool(os.environ.get("SARVAM_API_KEY", "").strip())


def _api_key() -> str:
    return os.environ.get("SARVAM_API_KEY", "").strip()


def _normalize_lang(lang: str | None) -> str:
    raw = (lang or "en-IN").strip()
    return SUPPORTED_SPEECH_LANGS.get(raw, SUPPORTED_SPEECH_LANGS.get(raw.split("-")[0].lower(), "en-IN"))


def _decode_audio_payload(audio_data_url: str, mime_hint: str = "audio/webm") -> tuple[bytes, str, str]:
    raw = (audio_data_url or "").strip()
    mime = mime_hint
    b64 = raw
    m = re.match(r"^data:([^;]+);base64,(.+)$", raw, flags=re.IGNORECASE | re.DOTALL)
    if m:
        mime = m.group(1).strip().lower()
        b64 = m.group(2)
    ext = "wav"
    if "webm" in mime:
        ext = "webm"
    elif "ogg" in mime:
        ext = "ogg"
    elif "mp4" in mime or "m4a" in mime:
        ext = "m4a"
    elif "mpeg" in mime or "mp3" in mime:
        ext = "mp3"
    return base64.b64decode(b64), f"recording.{ext}", mime


def transcribe_audio(
    audio_data_url: str,
    lang: str = "te-IN",
    mode: str = "transcribe",
    mime_type: str = "audio/webm",
) -> dict[str, Any]:
    """Transcribe spoken audio via Sarvam AI Saaras STT REST API."""
    if not is_configured():
        return {"ok": False, "configured": False, "error": "SARVAM_API_KEY is not configured."}

    try:
        audio_bytes, filename, mime = _decode_audio_payload(audio_data_url, mime_type)
        if not audio_bytes:
            return {"ok": False, "configured": True, "error": "Empty audio payload."}

        model = os.environ.get("SARVAM_STT_MODEL", "saaras:v4").strip() or "saaras:v4"
        url = f"{SARVAM_BASE}/speech-to-text"
        headers = {"api-subscription-key": _api_key()}
        files = {"file": (filename, audio_bytes, mime)}
        data = {
            "model": model,
            "mode": mode if mode in ("transcribe", "translate", "verbatim", "translit", "codemix") else "transcribe",
            "language_code": _normalize_lang(lang),
        }

        resp = requests.post(url, headers=headers, files=files, data=data, timeout=20)
        if resp.status_code >= 400:
            return {
                "ok": False,
                "configured": True,
                "error": f"Sarvam STT HTTP {resp.status_code}: {resp.text[:240]}",
            }
        payload = resp.json()
        return {
            "ok": True,
            "configured": True,
            "provider": "sarvam",
            "model": model,
            "transcript": str(payload.get("transcript", "")).strip(),
            "languageCode": payload.get("language_code") or _normalize_lang(lang),
        }
    except Exception as exc:
        return {"ok": False, "configured": True, "error": str(exc)}


def synthesize_speech(
    text: str,
    lang: str = "te-IN",
    speaker: str | None = None,
) -> dict[str, Any]:
    """Synthesize natural Indian/Telugu speech via Sarvam AI Bulbul TTS REST API."""
    clean = (text or "").strip()
    if not clean:
        return {"ok": False, "configured": is_configured(), "error": "Empty text."}
    if not is_configured():
        return {"ok": False, "configured": False, "error": "SARVAM_API_KEY is not configured."}

    try:
        model = os.environ.get("SARVAM_TTS_MODEL", "bulbul:v4-flash").strip() or "bulbul:v4-flash"
        chosen_speaker = (speaker or os.environ.get("SARVAM_TTS_SPEAKER", "simran_en_customer")).strip()
        lang_code = _normalize_lang(lang)
        url = f"{SARVAM_BASE}/text-to-speech"
        headers = {
            "api-subscription-key": _api_key(),
            "Content-Type": "application/json",
        }
        payload = {
            "text": clean[:1200],
            "language_code": lang_code,
            "model": model,
            "speaker": chosen_speaker,
        }

        resp = requests.post(url, headers=headers, json=payload, timeout=20)
        if resp.status_code >= 400:
            return {
                "ok": False,
                "configured": True,
                "error": f"Sarvam TTS HTTP {resp.status_code}: {resp.text[:240]}",
            }
        data = resp.json()
        audios = data.get("audios") or []
        if not audios:
            return {"ok": False, "configured": True, "error": "Sarvam TTS returned no audio."}

        return {
            "ok": True,
            "configured": True,
            "provider": "sarvam",
            "model": model,
            "speaker": chosen_speaker,
            "languageCode": lang_code,
            "audioBase64": audios[0],
            "mimeType": "audio/wav",
        }
    except Exception as exc:
        return {"ok": False, "configured": True, "error": str(exc)}
