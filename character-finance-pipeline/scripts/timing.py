"""Whisper word timings -> aligned script words -> per-frame timeline."""
import re

from align import align_words
from visemes import build_mouth_track

_WM = None


def whisper_words(wav_path):
    global _WM
    from faster_whisper import WhisperModel
    if _WM is None:
        _WM = WhisperModel("base.en", device="cpu", compute_type="int8")
    # decode with ffmpeg ourselves (sidesteps a PyAV version mismatch in faster-whisper)
    import subprocess
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav_path), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    segs, _ = _WM.transcribe(audio, word_timestamps=True, language="en", vad_filter=False)
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]


def script_words(lines):
    out = []
    for i, l in enumerate(lines):
        for w in l["text"].split():
            if re.search(r"[A-Za-z0-9]", w):
                out.append((w, i))
    return out


def build_timeline(lines, spans, heard, duration, fps):
    sw = script_words(lines)
    aligned = align_words([w for w, _ in sw], heard, total=duration)
    words = []
    for (w, li), (_, s, e) in zip(sw, aligned):
        # keep each word inside its own line's audio span (whisper can drift at gaps)
        ls, le = spans[li]
        s = min(max(s, ls), le - 0.02); e = min(max(e, s + 0.02), le)
        words.append({"w": w, "line": li, "s": round(s, 3), "e": round(e, 3)})
    mouth = build_mouth_track([(x["w"], x["s"], x["e"]) for x in words], duration, fps)
    n = len(mouth)
    emotion = ["neutral"] * n
    for i, l in enumerate(lines):
        s = spans[i][0]
        e = spans[i + 1][0] if i + 1 < len(lines) else duration
        for f in range(int(s * fps), min(n, int(e * fps))):
            emotion[f] = l["emotion"]
    if lines:
        for f in range(0, min(n, int(spans[0][0] * fps))):
            emotion[f] = lines[0]["emotion"]
    return {"fps": fps, "duration": duration, "words": words,
            "line_spans": [list(map(lambda v: round(v, 3), s)) for s in spans],
            "mouth": mouth, "emotion": emotion}
