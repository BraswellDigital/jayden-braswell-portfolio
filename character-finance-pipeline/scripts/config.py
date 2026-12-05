"""Shared constants for the BraswellFaceless pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
OUT = ROOT / "out"
WORK = ROOT / "work"

W, H, FPS = 1080, 1920, 30
SR = 24000  # audio sample rate used for mixing (Kokoro native)

# Phone-safe zone for ALL text (x0, y0, x1, y1). Keeps clear of the
# TikTok/Reels/Shorts top bar (~220px), right action rail (~140px) and
# bottom caption/username area (~420px).
SAFE = (60, 250, 940, 1500)

TARGET_BYTES = 8_000_000      # 8 MB hard cap (decimal, stricter than MiB)
MAX_SECONDS = 59.0
AUDIO_KBPS = 96

FONT_BOLD = str(ASSETS / "fonts" / "DejaVuSans-Bold.ttf")
FONT_REG = str(ASSETS / "fonts" / "DejaVuSans.ttf")

EMOTIONS = ("neutral", "smug", "jealous", "sweet", "angry", "scandalized")
GESTURES = ("wink", "fan", "lean", "hip")
MOUTHS = ("rest", "A", "E", "O", "M")
