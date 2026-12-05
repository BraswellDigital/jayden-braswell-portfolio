"""Draw an ORIGINAL placeholder adult character as layered PNGs (Tier A rig).

Used until you export your own VRoid character. Everything here is drawn from
code, so it is owned outright. Palettes per persona are in personas.json.

    python scripts/make_placeholder_rig.py vesper
"""
import json
import sys
from PIL import Image, ImageDraw, ImageFilter

from config import ASSETS, ROOT

LW, LH, S = 1000, 1300, 2  # logical layer size, supersample factor


def canvas():
    return Image.new("RGBA", (LW * S, LH * S), (0, 0, 0, 0))


def P(*pts):
    return [(x * S, y * S) for x, y in pts]


def B(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def save(img, path):
    img.resize((LW, LH), Image.LANCZOS).save(path)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + ((c[3],) if len(c) == 4 else ())


def draw_rig(pal, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    skin, hair, suit, shirt = pal["skin"], pal["hair"], pal["suit"], pal["shirt"]
    iris, lip, accent = pal["iris"], pal["lip"], pal["accent"]
    line = (45, 30, 40, 255)

    # ---------- base: hair back, torso, neck, face ----------
    img = canvas(); d = ImageDraw.Draw(img)
    # hair back: long, past shoulders
    d.ellipse(B(285, 170, 715, 640), fill=hair)
    d.polygon(P((300, 420), (700, 420), (760, 980), (640, 1010), (500, 760), (360, 1010), (240, 980)), fill=hair)
    # torso: blazer with shoulders (adult proportions: broad shoulders, defined waist)
    d.ellipse(B(150, 820, 420, 1000), fill=suit)
    d.ellipse(B(580, 820, 850, 1000), fill=suit)
    d.polygon(P((200, 880), (800, 880), (900, 1300), (100, 1300)), fill=suit)
    # neck
    d.polygon(P((452, 590), (548, 590), (560, 800), (440, 800)), fill=shade(skin, 0.93))
    d.polygon(P((452, 600), (548, 600), (548, 650), (500, 670), (452, 650)), fill=shade(skin, 0.82))
    # blouse V and collar
    d.polygon(P((410, 800), (590, 800), (560, 1060), (500, 1110), (440, 1060)), fill=shirt)
    d.polygon(P((440, 790), (500, 860), (420, 900)), fill=shade(shirt, 0.9))
    d.polygon(P((560, 790), (500, 860), (580, 900)), fill=shade(shirt, 0.9))
    # lapels
    d.polygon(P((410, 800), (470, 1080), (500, 1300), (300, 1300), (250, 900)), fill=shade(suit, 0.8))
    d.polygon(P((590, 800), (530, 1080), (500, 1300), (700, 1300), (750, 900)), fill=shade(suit, 0.8))
    d.line(P((410, 800), (470, 1080), (500, 1300)), fill=shade(suit, 0.6), width=4 * S)
    d.line(P((590, 800), (530, 1080), (500, 1300)), fill=shade(suit, 0.6), width=4 * S)
    # pocket square + pen (office look)
    d.polygon(P((640, 1010), (720, 1000), (712, 1040), (644, 1048)), fill=accent)
    d.rounded_rectangle(B(300, 960, 312, 1060), radius=5 * S, fill=(212, 175, 55, 255))
    # pendant necklace (simple, adult styling)
    d.arc(B(455, 760, 545, 860), 20, 160, fill=(212, 175, 55, 255), width=3 * S)
    d.ellipse(B(492, 850, 508, 868), fill=accent)
    # ears + earrings
    for ex in (340, 660):
        d.ellipse(B(ex - 22, 420, ex + 22, 495), fill=shade(skin, 0.95))
        d.ellipse(B(ex - 7, 492, ex + 7, 506), fill=(212, 175, 55, 255))
        d.line(P((ex, 506), (ex, 530)), fill=(212, 175, 55, 255), width=2 * S)
        d.ellipse(B(ex - 9, 528, ex + 9, 546), fill=accent)
    # face: longer oval with defined jaw and chin (reads adult, not childlike)
    d.ellipse(B(345, 235, 655, 590), fill=skin)
    d.polygon(P((350, 440), (650, 440), (615, 560), (540, 640), (500, 650), (460, 640), (385, 560)), fill=skin)
    # cheekbone contour + nose
    d.arc(B(360, 430, 440, 560), 110, 200, fill=shade(skin, 0.86), width=3 * S)
    d.arc(B(560, 430, 640, 560), -20, 70, fill=shade(skin, 0.86), width=3 * S)
    d.line(P((505, 470), (512, 515), (498, 520)), fill=shade(skin, 0.72), width=3 * S)
    save(img, out_dir / "base.png")

    # ---------- eyes ----------
    def eye_layer(kind):
        im = canvas(); dd = ImageDraw.Draw(im)
        for cx, flip in ((432, 1), (568, -1)):
            if kind == "closed":
                dd.arc(B(cx - 42, 430, cx + 42, 470), 200, 340, fill=line, width=5 * S)
                dd.line(P((cx + 40 * flip, 445), (cx + 52 * flip, 438)), fill=line, width=4 * S)
                continue
            top = 418 if kind == "open" else 436
            dd.ellipse(B(cx - 40, top, cx + 40, 466), fill=(250, 248, 245, 255))
            dd.ellipse(B(cx - 20, max(top, 420), cx + 20, 466), fill=iris)
            dd.ellipse(B(cx - 9, max(top, 432), cx + 9, 458), fill=shade(iris, 0.35))
            dd.ellipse(B(cx - 13, max(top + 2, 426), cx - 3, max(top + 12, 436)), fill=(255, 255, 255, 230))
            # heavy upper lash line + wing
            dd.line(P((cx - 42, top + 14), (cx - 20, top), (cx + 20, top), (cx + 42, top + 12)), fill=line, width=6 * S, joint="curve")
            dd.line(P((cx + 40 * flip, top + 10), (cx + 56 * flip, top + 2)), fill=line, width=4 * S)
            dd.line(P((cx - 30, 468), (cx + 30, 468)), fill=shade(skin, 0.7), width=2 * S)
            if kind == "half":
                dd.chord(B(cx - 44, 405, cx + 44, 470), 180, 360, fill=shade(skin, 0.9))
                dd.line(P((cx - 44, 437), (cx + 44, 437)), fill=line, width=6 * S)
        return im
    for k in ("open", "half", "closed"):
        save(eye_layer(k), out_dir / f"eyes_{k}.png")

    # ---------- brows per expression ----------
    brows = {
        "neutral": [((392, 398), (472, 392)), ((528, 392), (608, 398))],
        "smug":    [((392, 400), (472, 396)), ((528, 382), (608, 392))],
        "jealous": [((392, 392), (472, 404)), ((528, 404), (608, 392))],
        "sweet":   [((392, 392), (472, 388)), ((528, 388), (608, 392))],
        "angry":   [((392, 386), (472, 408)), ((528, 408), (608, 386))],
    }
    for name, segs in brows.items():
        im = canvas(); dd = ImageDraw.Draw(im)
        for a, b in segs:
            dd.line(P(a, b), fill=shade(hair, 0.7), width=8 * S)
        save(im, out_dir / f"brows_{name}.png")

    # ---------- mouths (lip-sync shapes + idle rests per expression) ----------
    def mouth(kind):
        im = canvas(); dd = ImageDraw.Draw(im)
        cx, cy = 500, 572
        dark, tongue = (90, 30, 40, 255), (200, 90, 100, 255)
        if kind == "A":
            dd.ellipse(B(cx - 30, cy - 14, cx + 30, cy + 30), fill=dark, outline=lip, width=4 * S)
            dd.ellipse(B(cx - 16, cy + 10, cx + 16, cy + 28), fill=tongue)
        elif kind == "E":
            dd.rounded_rectangle(B(cx - 36, cy - 8, cx + 36, cy + 14), radius=10 * S, fill=dark, outline=lip, width=4 * S)
            dd.rectangle(B(cx - 28, cy - 6, cx + 28, cy), fill=(245, 245, 240, 255))
        elif kind == "O":
            dd.ellipse(B(cx - 16, cy - 12, cx + 16, cy + 22), fill=dark, outline=lip, width=5 * S)
        elif kind == "M":
            dd.line(P((cx - 28, cy + 2), (cx + 28, cy + 2)), fill=lip, width=8 * S)
        elif kind == "rest_neutral":
            dd.line(P((cx - 24, cy), (cx, cy + 3), (cx + 24, cy)), fill=lip, width=6 * S, joint="curve")
        elif kind == "rest_smug":
            dd.line(P((cx - 26, cy + 4), (cx + 6, cy + 4), (cx + 30, cy - 8)), fill=lip, width=6 * S, joint="curve")
        elif kind == "rest_sweet":
            dd.arc(B(cx - 30, cy - 22, cx + 30, cy + 10), 20, 160, fill=lip, width=6 * S)
        elif kind == "rest_jealous":
            dd.ellipse(B(cx - 12, cy - 4, cx + 12, cy + 10), fill=lip)
        elif kind == "rest_angry":
            dd.arc(B(cx - 28, cy, cx + 28, cy + 26), 200, 340, fill=lip, width=6 * S)
        return im
    for k in ("A", "E", "O", "M", "rest_neutral", "rest_smug", "rest_sweet", "rest_jealous", "rest_angry"):
        save(mouth(k), out_dir / f"mouth_{k}.png")

    # ---------- front: side-swept bangs + glasses ----------
    im = canvas(); dd = ImageDraw.Draw(im)
    dd.pieslice(B(320, 190, 680, 520), 180, 360, fill=hair)
    dd.polygon(P((330, 330), (420, 250), (560, 240), (470, 330), (400, 420), (350, 470)), fill=hair)
    dd.polygon(P((560, 240), (680, 320), (670, 470), (640, 360), (600, 300)), fill=hair)
    dd.polygon(P((470, 250), (600, 250), (520, 340), (455, 360)), fill=shade(hair, 1.15))
    if pal.get("glasses", True):
        g = pal.get("glasses_color", (60, 40, 50, 255))
        dd.rounded_rectangle(B(382, 412, 482, 478), radius=16 * S, outline=g, width=4 * S)
        dd.rounded_rectangle(B(518, 412, 618, 478), radius=16 * S, outline=g, width=4 * S)
        dd.line(P((482, 432), (518, 432)), fill=g, width=4 * S)
        dd.line(P((382, 430), (348, 440)), fill=g, width=4 * S)
        dd.line(P((618, 430), (652, 440)), fill=g, width=4 * S)
    save(im, out_dir / "front.png")

    # ---------- expression extras ----------
    im = canvas(); dd = ImageDraw.Draw(im)
    for cx in (410, 590):
        dd.ellipse(B(cx - 38, 488, cx + 38, 518), fill=(240, 110, 130, 110))
    save(im.filter(ImageFilter.GaussianBlur(6 * S)), out_dir / "extra_blush.png")
    im = canvas(); dd = ImageDraw.Draw(im)  # cartoon "annoyed" cross mark
    for a, b in (((612, 300), (640, 328)), ((640, 300), (612, 328)), ((600, 314), (652, 314))):
        pass
    for ang in (0, 1, 2, 3):
        x, y = 626 + (12 if ang in (0, 3) else -12), 314 + (12 if ang in (0, 1) else -12)
        dd.arc(B(x - 14, y - 14, x + 14, y + 14), 90 * ang, 90 * ang + 90, fill=(220, 40, 60, 255), width=5 * S)
    save(im, out_dir / "extra_anger.png")
    im = canvas(); dd = ImageDraw.Draw(im)  # jealous gloom lines
    for x in (380, 405, 430):
        dd.line(P((x, 330), (x, 375)), fill=(80, 60, 120, 170), width=4 * S)
    save(im, out_dir / "extra_gloom.png")

    rig = {
        "mode": "layers", "size": [LW, LH], "pivot": [500, 760],
        "order": ["base", "eyes", "brows", "mouth", "front", "extra"],
        "expressions": {
            "neutral": {"eyes": "open", "brows": "neutral", "rest": "rest_neutral", "extra": []},
            "smug": {"eyes": "half", "brows": "smug", "rest": "rest_smug", "extra": []},
            "jealous": {"eyes": "half", "brows": "jealous", "rest": "rest_jealous", "extra": ["gloom", "blush"]},
            "sweet": {"eyes": "open", "brows": "sweet", "rest": "rest_sweet", "extra": ["blush"]},
            "angry": {"eyes": "open", "brows": "angry", "rest": "rest_angry", "extra": ["anger"]},
        },
    }
    (out_dir / "rig.json").write_text(json.dumps(rig, indent=2))
    return out_dir


if __name__ == "__main__":
    personas = json.loads((ROOT / "personas.json").read_text())
    for key in sys.argv[1:] or personas:
        pal = {k: tuple(v) if isinstance(v, list) else v for k, v in personas[key]["palette"].items()}
        print(draw_rig(pal, ASSETS / "rig" / key))
