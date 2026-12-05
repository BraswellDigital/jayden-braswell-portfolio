"""Screen layout inside the phone-safe zone. All text boxes are (x0, y0, x1, y1)."""
from functools import lru_cache
from PIL import ImageFont

from config import SAFE, FONT_BOLD

CX = (SAFE[0] + SAFE[2]) // 2
MAX_W = SAFE[2] - SAFE[0] - 20
HOOK_TOP = SAFE[1] + 12
HUD_TOP = 520
CAPTION_BAND = (SAFE[0], 1255, SAFE[2], 1490)
CAPTION_CY = 1365
STROKE = 7


@lru_cache(maxsize=256)
def font(size, path=FONT_BOLD):
    return ImageFont.truetype(path, size)


def text_w(text, size):
    l, t, r, b = font(size).getbbox(text, stroke_width=STROKE)
    return r - l


def chunk_words(words, max_words=4, max_chars=22):
    chunks, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or len(" ".join(cur + [w])) > max_chars):
            chunks.append(cur)
            cur = []
        cur.append(w)
        if w[-1] in ".?!":
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def fit_caption(words, size=78):
    text = " ".join(words)
    while size > 30 and text_w(text, size) > MAX_W:
        size -= 2
    w = text_w(text, size)
    h = int(size * 1.25)
    box = (CX - w // 2, CAPTION_CY - h // 2, CX + w // 2 + 1, CAPTION_CY + h // 2)
    return box, size


def _wrap(text, size, max_w):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and text_w(t, size) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def fit_hook(text, size=66, max_lines=3):
    while True:
        lines = _wrap(text, size, MAX_W)
        if (len(lines) <= max_lines and all(text_w(l, size) <= MAX_W for l in lines)) or size <= 30:
            break
        size -= 2
    lh = int(size * 1.18)
    w = max(text_w(l, size) for l in lines)
    box = (CX - w // 2, HOOK_TOP, CX + w // 2 + 1, HOOK_TOP + lh * len(lines))
    return lines, size, box


def hud_panel_box(n_bars):
    return (SAFE[0], HUD_TOP, SAFE[0] + 560, HUD_TOP + 64 + 62 * n_bars)


# Character placement (layer is 1000x1300, scaled CHAR_SCALE, neck pivot at x=540)
CHAR_SCALE = 1.08
CHAR_TOP = 530
CHAR_LEFT = 540 - int(500 * CHAR_SCALE)
# face area in screen space: eyes to chin (layer y 380..650, x 330..670)
FACE_BOX = (CHAR_LEFT + int(330 * CHAR_SCALE), CHAR_TOP + int(380 * CHAR_SCALE),
            CHAR_LEFT + int(670 * CHAR_SCALE), CHAR_TOP + int(650 * CHAR_SCALE))


def vote_box():
    """Shown in place of the HUD panel during the vote line."""
    return (SAFE[0] + 20, HUD_TOP, SAFE[2] - 20, HUD_TOP + 260)


def nfa_box():
    """End card, shown in place of the HUD panel in the last seconds."""
    return (CX - 360, HUD_TOP + 20, CX + 360, HUD_TOP + 120)
