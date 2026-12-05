"""Text-to-speech backends.

kokoro (default, local, free, Apache-2.0)
elevenlabs (optional): only if you set ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID
in his own shell. The key is read from the environment and never written anywhere.
"""
import json
import os
import urllib.request

import numpy as np

from config import SR

LEAD_IN, LINE_GAP = 0.25, 0.30
_KP = None


def _kokoro(text, voice, speed):
    global _KP
    if _KP is None:
        from kokoro import KPipeline
        _KP = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    chunks = [r.audio.numpy() for r in _KP(text, voice=voice, speed=speed) if r.audio is not None]
    return np.concatenate(chunks).astype(np.float32)


def _elevenlabs(text, voice_id):
    key = os.environ["ELEVENLABS_API_KEY"]
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=pcm_24000",
        data=json.dumps({"text": text, "model_id": "eleven_multilingual_v2"}).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        pcm = np.frombuffer(r.read(), dtype=np.int16)
    return (pcm / 32768.0).astype(np.float32)


def backend_name():
    want = os.environ.get("BF_TTS", "kokoro")
    if want == "elevenlabs" and os.environ.get("ELEVENLABS_API_KEY") and os.environ.get("ELEVENLABS_VOICE_ID"):
        return "elevenlabs"
    return "kokoro"


def synth_lines(lines, persona):
    """Returns (audio float32 @ SR, [(line_start, line_end)])."""
    be = backend_name()
    parts, spans, t = [np.zeros(int(LEAD_IN * SR), np.float32)], [], LEAD_IN
    for l in lines:
        text = l.get("say", l["text"])
        a = (_elevenlabs(text, os.environ["ELEVENLABS_VOICE_ID"]) if be == "elevenlabs"
             else _kokoro(text, persona["voice"], persona.get("speed", 1.0)))
        spans.append((t, t + len(a) / SR))
        parts += [a, np.zeros(int(LINE_GAP * SR), np.float32)]
        t += len(a) / SR + LINE_GAP
    return np.concatenate(parts), spans, be
