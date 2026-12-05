"""Retro game HUD for Miss Delphine: pixel fonts, chunky 8-bit bars, RPG dialog captions,
temper alarm (flash + shake), scanline/CRT pass applied to the HUD layer only.

Rule: every text element is fitted to its panel. If it cannot fit at the smallest
allowed size it is NOT drawn (never overflows).
"""
import random
from functools import lru_cache

import numpy as np
from PIL import ImageFont

import layout as L
from config import ASSETS, SAFE

PIXEL = str(ASSETS / "fonts" / "PressStart2P.woff")
DIALOG = str(ASSETS / "fonts" / "PressStart2P.woff")  # Pixelify drew C like O and B like G

COL = {"bg": (24, 10, 22, 225), "frame": (246, 236, 214, 255), "frame2": (78, 30, 70, 255),
       "text": (245, 240, 235, 255), "spoken": (255, 226, 160, 255), "kw": (255, 64, 96, 255),
       "TRUST": (240, 200, 90), "TEMPER": (230, 30, 60), "SAVINGS": (96, 200, 120),
       "DEBT": (200, 70, 60), "CHARM": (240, 120, 190), "empty": (60, 36, 56, 255)}
SEGMENTS = 16


@lru_cache(maxsize=128)
def font(path, size):
    return ImageFont.truetype(path, size)


def text_w(text, path, size):
    return font(path, size).getlength(text)


def fit_size(text, path, max_w, sizes):
    for s in sizes:
        if text_w(text, path, s) <= max_w:
            return s
    return None


# ----------------------------------------------------------- layout (full-res px)
def hud_box(n_bars):
    return (SAFE[0], 520, SAFE[0] + 580, 520 + 76 + 58 * n_bars)


def dialog_box():
    return (SAFE[0], 1262, SAFE[2], 1490)


def nfa_box():
    return (L.CX - 380, 540, L.CX + 380, 650)


def vote_box():
    return (SAFE[0] + 20, 520, SAFE[2] - 20, 800)


def name_tag_layout(name, n_bars=3):
    x0, y0, x1, _ = hud_box(n_bars)
    panel = (x0 + 14, y0 + 12, x1 - 14, y0 + 64)
    tx = panel[0] + 56
    size = fit_size(name, PIXEL, panel[2] - 10 - tx, (32, 24, 16))
    if size is None:
        return None
    return {"panel": panel, "icon": (panel[0] + 10, panel[1] + 10), "size": size,
            "text_box": (tx, panel[1] + (52 - size) // 2, tx + text_w(name, PIXEL, size), panel[1] + (52 + size) // 2)}


def bar_label_layout(label, row=0, n_bars=3):
    x0, y0, x1, _ = hud_box(n_bars)
    by = y0 + 80 + 58 * row
    bar_x0, bar_x1 = x0 + 222, x1 - 104
    size = fit_size(label, PIXEL, bar_x0 - 14 - (x0 + 20), (24, 16))
    if size is None:
        return None
    return {"size": size, "text_box": (x0 + 20, by + 8, x0 + 20 + text_w(label, PIXEL, size), by + 8 + size),
            "bar_x0": bar_x0, "bar_x1": bar_x1, "y": by, "value_x": bar_x1 + 12}


def dialog_layout(words):
    box = dialog_box()
    text = " ".join(words)
    inner = (box[0] + 34, box[2] - 34)
    size = fit_size(text, DIALOG, inner[1] - inner[0], (40, 36, 32, 28))
    if size is None:
        return None
    w = text_w(text, DIALOG, size)
    x = (box[0] + box[2]) / 2 - w / 2
    cy = (box[1] + box[3]) // 2
    return {"box": box, "size": size, "text_box": (x, cy - size // 2, x + w, cy + size // 2), "cy": cy}


def temper_alert(v):
    return v >= 0.95


# ----------------------------------------------------------- drawing
def frame_box(d, box, alpha=1.0):
    x0, y0, x1, y1 = [int(v) for v in box]
    a = lambda c: c[:3] + (int(c[3] * alpha),)
    d.rectangle((x0 + 8, y0, x1 - 8, y1), fill=a(COL["bg"]))           # notched pixel corners
    d.rectangle((x0, y0 + 8, x1, y1 - 8), fill=a(COL["bg"]))
    for (ax, ay, bx, by) in ((x0 + 8, y0, x1 - 8, y0 + 4), (x0 + 8, y1 - 4, x1 - 8, y1),
                             (x0, y0 + 8, x0 + 4, y1 - 8), (x1 - 4, y0 + 8, x1, y1 - 8),
                             (x0 + 4, y0 + 4, x0 + 8, y0 + 8), (x1 - 8, y0 + 4, x1 - 4, y0 + 8),
                             (x0 + 4, y1 - 8, x0 + 8, y1 - 4), (x1 - 8, y1 - 8, x1 - 4, y1 - 4)):
        d.rectangle((ax, ay, bx - 1, by - 1), fill=a(COL["frame"]))
    d.rectangle((x0 + 10, y0 + 10, x1 - 10, y0 + 13), fill=a(COL["frame2"]))
    d.rectangle((x0 + 10, y1 - 13, x1 - 10, y1 - 10), fill=a(COL["frame2"]))


MAGNOLIA = ["..WW.WW.", ".WWWWWWW", "WWWYYWWW", ".WWYYWW.", "WWWWWWWW", ".GWWWWG.", "GG.WW.GG", ".G....G."]
HEART = [".XX...XX.", "XXXX.XXXX", "XXXXXXXXX", "XXXXXXXXX", ".XXXXXXX.", "..XXXXX..", "...XXX...", "....X...."]
BLOSSOM = ["...PP...", ".P.PP.P.", "PPPPPPPP", ".PPYYPP.", ".PPYYPP.", "PPPPPPPP", ".P.PP.P.", "...PP..."]


def pixel_art(d, pattern, x, y, scale, colors):
    for j, row in enumerate(pattern):
        for i, ch in enumerate(row):
            if ch in colors:
                d.rectangle((x + i * scale, y + j * scale, x + (i + 1) * scale - 1, y + (j + 1) * scale - 1), fill=colors[ch])


def draw_hud(d, bars, values, t, frame, name, value_fmt=None):
    """bars: list of names; values: {bar: (value, delta_age, delta)}."""
    alert = "TEMPER" in values and temper_alert(values["TEMPER"][0])
    shake = (random.Random(frame).randint(-6, 6), random.Random(frame + 7).randint(-4, 4)) if alert else (0, 0)
    box = hud_box(len(bars))
    box = (box[0] + shake[0], box[1] + shake[1], box[2] + shake[0], box[3] + shake[1])
    frame_box(d, box)
    nt = name_tag_layout(name, len(bars))
    if nt:
        ix, iy = nt["icon"]
        pixel_art(d, MAGNOLIA, ix + shake[0], iy + shake[1], 4,
                  {"W": (246, 236, 214, 255), "Y": (214, 190, 120, 255), "G": (64, 104, 72, 255)})
        tb = nt["text_box"]
        d.text((tb[0] + shake[0], tb[1] + shake[1]), name, font=font(PIXEL, nt["size"]), fill=COL["frame"])
    for i, b in enumerate(bars):
        lay = bar_label_layout(b, i, len(bars))
        if lay is None:
            continue
        v, age, delta = values[b]
        y = lay["y"] + shake[1]
        col = COL.get(b, (240, 240, 240))
        if b == "TEMPER" and alert and (frame // 4) % 2:
            col = (255, 255, 255)
        tb = lay["text_box"]
        d.text((tb[0] + shake[0], y + 8), b, font=font(PIXEL, lay["size"]), fill=COL["text"])
        bx0, bx1 = lay["bar_x0"] + shake[0], lay["bar_x1"] + shake[0]
        d.rectangle((bx0 - 4, y + 2, bx1 + 4, y + 42), fill=(10, 4, 10, 255))
        seg_w = (bx1 - bx0) / SEGMENTS
        lit = int(round(max(0.0, min(1.0, v)) * SEGMENTS))
        for s in range(SEGMENTS):
            sx = bx0 + s * seg_w
            c = col + (255,) if s < lit else COL["empty"]
            d.rectangle((int(sx + 2), y + 6, int(sx + seg_w - 2), y + 38), fill=c)
            if s < lit:
                d.rectangle((int(sx + 2), y + 6, int(sx + seg_w - 2), y + 11), fill=(255, 255, 255, 90))
        val = f"{int(round(v * 100))}"
        vs = fit_size(val, PIXEL, box[2] - 14 - (lay["value_x"] + shake[0]), (24, 16))
        if vs:
            d.text((lay["value_x"] + shake[0], y + 10), val, font=font(PIXEL, vs), fill=COL["text"])
        side_x = box[2] + 12  # badges live just right of the panel, on their own row
        if b == "TEMPER" and alert:
            d.text((side_x, y + 8), "MAX!", font=font(PIXEL, 24),
                   fill=(255, 64, 96, 255) if (frame // 4) % 2 else (255, 255, 255, 255),
                   stroke_width=3, stroke_fill=(10, 4, 10, 255))
        elif age is not None and delta:
            pop = f"{'+' if delta > 0 else ''}{int(round(delta * 100))}"
            a = int(255 * (1 - age))
            d.text((side_x, y + 8 - int(10 * age)), pop, font=font(PIXEL, 24), fill=col + (a,),
                   stroke_width=3, stroke_fill=(10, 4, 10, a))


def draw_dialog(d, chunk, t, keywords, frame):
    if chunk is None:
        return
    words = [w["w"] for w in chunk["words"]]
    lay = dialog_layout(words)
    frame_box(d, lay["box"] if lay else dialog_box())
    if lay is None:
        return  # text hidden rather than overflowing
    f = font(DIALOG, lay["size"])
    x = lay["text_box"][0]
    sp = f.getlength(" ")
    for w in chunk["words"]:
        bare = w["w"].strip(".,!?;:\"'()").lower()
        col = COL["kw"] if bare in keywords else (COL["spoken"] if w["s"] <= t < w["e"] + 0.05 else COL["text"])
        d.text((x, lay["cy"]), w["w"], font=f, fill=col, anchor="lm")
        x += f.getlength(w["w"]) + sp
    if (frame // 10) % 2:  # blinking advance arrow
        bx, by = lay["box"][2] - 40, lay["box"][3] - 34
        d.polygon([(bx, by), (bx + 20, by), (bx + 10, by + 12)], fill=COL["frame"])


def draw_vote(d, vote):
    box = vote_box(); frame_box(d, box)
    prompt = vote.get("prompt", "WHICH ONE ARE YOU?")
    ps = fit_size(prompt, PIXEL, box[2] - box[0] - 48, (24, 16))
    if ps:
        d.text(((box[0] + box[2]) / 2, box[1] + 46), prompt, font=font(PIXEL, ps), fill=COL["frame"], anchor="mm")
    mid = (box[0] + box[2]) // 2
    for side, opt in (("a", vote["a"]), ("b", vote["b"])):
        cx = (box[0] + mid) // 2 if side == "a" else (mid + box[2]) // 2
        if opt["color"] == "black":
            for ox, oy in ((-5, 0), (5, 0), (0, -5), (0, 5), (-4, -4), (4, -4), (-4, 4), (4, 4)):  # cream outline, all sides
                pixel_art(d, HEART, cx - 45 + ox, box[1] + 90 + oy, 10, {"X": (246, 236, 214, 255)})
            pixel_art(d, HEART, cx - 45, box[1] + 90, 10, {"X": (16, 12, 16, 255)})
        else:
            pixel_art(d, BLOSSOM, cx - 40, box[1] + 90, 10, {"P": (255, 150, 200, 255), "Y": (255, 230, 150, 255)})
        ls = fit_size(opt["label"], PIXEL, (mid - box[0]) - 40, (24, 16))
        if ls:
            d.text((cx, box[1] + 230), opt["label"], font=font(PIXEL, ls), fill=COL["text"], anchor="mm")
    d.text((mid, box[1] + 135), "OR", font=font(PIXEL, 24), fill=COL["kw"], anchor="mm")


def draw_nfa(d, alpha):
    box = nfa_box(); frame_box(d, box, alpha)
    txt = "NOT FINANCIAL ADVICE."
    s = fit_size(txt, PIXEL, box[2] - box[0] - 48, (32, 24, 16))
    if s:
        d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), txt, font=font(PIXEL, s),
               fill=(255, 64, 96, int(255 * alpha)), anchor="mm")


def crt(overlay):
    """Scanlines + slight RGB split on the HUD layer only (character/scene untouched)."""
    a = np.asarray(overlay).copy()
    a[1::3, :, :3] = (a[1::3, :, :3] * 0.72).astype(np.uint8)
    a[:, 2:, 0] = a[:, :-2, 0]  # red channel nudged 2px right
    from PIL import Image
    return Image.fromarray(a, "RGBA")


def hook_layout(text, max_lines=3):
    """Top hook line in the pixel font: largest size that fits in <= max_lines, else None."""
    max_w = SAFE[2] - SAFE[0] - 80
    for size in (40, 32, 24, 16):
        lines, cur = [], ""
        for w in text.upper().split():
            t = (cur + " " + w).strip()
            if cur and text_w(t, PIXEL, size) > max_w:
                lines.append(cur); cur = w
            else:
                cur = t
        lines.append(cur)
        if len(lines) <= max_lines and all(text_w(l, PIXEL, size) <= max_w for l in lines):
            lh = int(size * 1.5)
            top = SAFE[1] + 14
            box = (SAFE[0] + 10, top, SAFE[2] - 10, top + 40 + lh * len(lines))
            return {"lines": lines, "size": size, "lh": lh, "box": box}
    return None


def draw_hook(d, text):
    lay = hook_layout(text)
    if lay is None:
        return
    frame_box(d, lay["box"])
    cx = (lay["box"][0] + lay["box"][2]) / 2
    for i, ln in enumerate(lay["lines"]):
        d.text((cx, lay["box"][1] + 20 + lay["lh"] * i + lay["lh"] / 2), ln, font=font(PIXEL, lay["size"]),
               fill=(255, 226, 160, 255), anchor="mm")
