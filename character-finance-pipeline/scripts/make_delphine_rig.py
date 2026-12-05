"""Draw ORIGINAL 2D reference art / fallback rig for Miss Delphine Vane (layered PNGs).

Southern Gothic belle, mid-30s: black lace high-collar gown, pinned-up dark curls,
magnolia, cameo choker, black lace fan. Waist-up. Owned outright (drawn from code).

    .venv/bin/python scripts/make_delphine_rig.py
"""
import json
import math
import random
from PIL import Image, ImageDraw, ImageFilter

from config import ASSETS

LW, LH, S = 1000, 1300, 2
PAL = {
    "skin": (238, 206, 186, 255), "hair": (34, 22, 30, 255), "hair_hi": (70, 44, 62, 255),
    "gown": (16, 12, 16, 255), "lace": (58, 30, 54, 255), "plum": (78, 30, 70, 255),
    "crimson": (163, 18, 46, 255), "cream": (246, 236, 214, 255), "bayou": (64, 104, 72, 255),
    "iris": (94, 125, 74, 255), "line": (36, 20, 28, 255), "gold": (196, 160, 80, 255),
}


def C(): return Image.new("RGBA", (LW * S, LH * S), (0, 0, 0, 0))
def P(*pts): return [(x * S, y * S) for x, y in pts]
def B(x0, y0, x1, y1): return [x0 * S, y0 * S, x1 * S, y1 * S]
def sh(c, k): return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (c[3],)
def save(im, path): im.resize((LW, LH), Image.LANCZOS).save(path)


def lace(d, box, rnd, n=60, col=PAL["lace"]):
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y, r = rnd.randint(x0, x1), rnd.randint(y0, y1), rnd.randint(8, 18)
        for k in range(5):  # five-petal lace flower motif
            a = 2 * math.pi * k / 5
            d.ellipse(B(x + r * math.cos(a) - r * .45, y + r * math.sin(a) - r * .45,
                        x + r * math.cos(a) + r * .45, y + r * math.sin(a) + r * .45), outline=col, width=2 * S)
        d.ellipse(B(x - 3, y - 3, x + 3, y + 3), fill=col)


def curl(d, x, y, length, side, col):
    for i in range(length):
        cx = x + side * 14 * math.sin(i * 1.3)
        d.ellipse(B(cx - 16, y + i * 24 - 16, cx + 16, y + i * 24 + 16), fill=col)


def magnolia(d, cx, cy, r):
    for k in range(3):  # leaves
        a = math.radians(200 + k * 40)
        d.ellipse(B(cx + r * 1.2 * math.cos(a) - r * .9, cy + r * 1.2 * math.sin(a) - r * .4,
                    cx + r * 1.2 * math.cos(a) + r * .9, cy + r * 1.2 * math.sin(a) + r * .4), fill=PAL["bayou"])
    for k in range(6):
        a = 2 * math.pi * k / 6 + .3
        px, py = cx + r * .6 * math.cos(a), cy + r * .6 * math.sin(a)
        d.ellipse(B(px - r * .55, py - r * .55, px + r * .55, py + r * .55), fill=PAL["cream"], outline=(220, 205, 180, 255), width=S)
    d.ellipse(B(cx - r * .25, cy - r * .25, cx + r * .25, cy + r * .25), fill=(214, 190, 120, 255))


def draw(out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(9)
    skin, hair, line = PAL["skin"], PAL["hair"], PAL["line"]

    # ---------------- base ----------------
    im = C(); d = ImageDraw.Draw(im)
    # updo mass + bun behind head
    d.ellipse(B(330, 150, 670, 470), fill=hair)
    d.ellipse(B(400, 95, 600, 250), fill=hair)
    d.ellipse(B(430, 110, 560, 200), fill=PAL["hair_hi"])
    # bare shoulders, arms and collarbones (off-the-shoulder gown), drawn 60px low then lifted
    body = C(); d = ImageDraw.Draw(body)
    d.ellipse(B(215, 780, 405, 900), fill=skin); d.ellipse(B(595, 780, 785, 900), fill=skin)
    d.polygon(P((300, 790), (700, 790), (760, 900), (240, 900)), fill=skin)
    d.polygon(P((205, 840), (290, 840), (300, 1300), (175, 1300)), fill=sh(skin, .96))
    d.polygon(P((795, 840), (710, 840), (700, 1300), (825, 1300)), fill=sh(skin, .96))
    d.line(P((380, 815), (470, 832)), fill=sh(skin, .84), width=3 * S)   # collarbones
    d.line(P((620, 815), (530, 832)), fill=sh(skin, .84), width=3 * S)
    # sheer black lace sleeves from the upper arm down
    sl = C(); dsl = ImageDraw.Draw(sl)
    dsl.polygon(P((195, 925), (300, 925), (305, 1300), (165, 1300)), fill=(16, 12, 16, 170))
    dsl.polygon(P((805, 925), (700, 925), (695, 1300), (835, 1300)), fill=(16, 12, 16, 170))
    lace(dsl, (170, 930, 300, 1300), rnd, n=16); lace(dsl, (700, 930, 830, 1300), rnd, n=16)
    body.alpha_composite(sl)
    for cx in (248, 752):  # ruffled off-shoulder bands
        for k in range(5):
            d.ellipse(B(cx - 62 + k * 26, 890, cx - 30 + k * 26, 940), fill=PAL["gown"], outline=PAL["plum"], width=S)
    # curvy corseted bodice with a sweetheart neckline
    d.ellipse(B(318, 890, 506, 1070), fill=PAL["gown"]); d.ellipse(B(494, 890, 682, 1070), fill=PAL["gown"])
    d.polygon(P((300, 980), (700, 980), (660, 1180), (640, 1300), (360, 1300), (340, 1180)), fill=PAL["gown"])
    d.polygon(P((470, 930), (530, 930), (500, 990)), fill=PAL["gown"])
    d.line(P((500, 905), (500, 948)), fill=sh(skin, .78), width=3 * S)   # soft centre shading
    lace(d, (310, 960, 690, 1300), rnd, n=48)
    for cx0 in (330, 512):  # lace trim along the neckline
        for k in range(7):
            ang = math.radians(200 + k * 23)
            x, y = cx0 + 84 + 94 * math.cos(ang), 980 + 90 * math.sin(ang)
            d.ellipse(B(x - 9, y - 9, x + 9, y + 9), fill=PAL["gown"], outline=PAL["crimson"], width=2 * S)
    d.arc(B(330, 900, 494, 1060), 205, 335, fill=sh(PAL["plum"], 1.6), width=3 * S)  # sheen
    d.arc(B(506, 900, 670, 1060), 205, 335, fill=sh(PAL["plum"], 1.6), width=3 * S)
    for y in range(1080, 1290, 40):  # corset lacing
        d.line(P((476, y), (524, y + 20)), fill=PAL["crimson"], width=3 * S)
        d.line(P((524, y), (476, y + 20)), fill=PAL["crimson"], width=3 * S)
    d.line(P((420, 1060), (400, 1300)), fill=PAL["plum"], width=4 * S); d.line(P((580, 1060), (600, 1300)), fill=PAL["plum"], width=4 * S)
    d = ImageDraw.Draw(im)
    lifted = Image.new("RGBA", body.size, (0, 0, 0, 0)); lifted.paste(body.crop((0, 60 * S, body.width, body.height)), (0, 0))
    edge = body.crop((0, body.height - S, body.width, body.height)).resize((body.width, 60 * S))
    lifted.paste(edge, (0, body.height - 60 * S))
    # neck
    d.polygon(P((455, 590), (545, 590), (565, 760), (435, 760)), fill=sh(skin, .95))
    d.polygon(P((455, 600), (545, 600), (545, 650), (500, 668), (455, 650)), fill=sh(skin, .84))
    im.alpha_composite(lifted)
    # cameo choker on the bare neck
    d.rectangle(B(452, 668, 548, 684), fill=PAL["crimson"])
    d.ellipse(B(482, 660, 518, 702), fill=PAL["gold"]); d.ellipse(B(487, 665, 513, 697), fill=PAL["cream"])
    d.ellipse(B(495, 670, 507, 681), fill=sh(PAL["plum"], 1.3)); d.polygon(P((493, 681), (509, 681), (505, 692), (497, 692)), fill=sh(PAL["plum"], 1.3))
    # ears + pearl drops
    for ex in (340, 660):
        d.ellipse(B(ex - 20, 420, ex + 20, 492), fill=sh(skin, .95))
        d.line(P((ex, 492), (ex, 520)), fill=PAL["gold"], width=2 * S)
        d.ellipse(B(ex - 9, 518, ex + 9, 540), fill=(240, 236, 230, 255))
    # face: long oval, defined jaw, mature
    d.ellipse(B(345, 240, 655, 590), fill=skin)
    d.polygon(P((350, 440), (650, 440), (612, 560), (538, 638), (500, 648), (462, 638), (388, 560)), fill=skin)
    d.arc(B(360, 430, 440, 560), 110, 200, fill=sh(skin, .85), width=3 * S)
    d.arc(B(560, 430, 640, 560), -20, 70, fill=sh(skin, .85), width=3 * S)
    d.line(P((504, 468), (511, 514), (497, 519)), fill=sh(skin, .72), width=3 * S)
    d.ellipse(B(548, 592, 554, 598), fill=line)  # beauty mark
    # smoky eyeshadow
    sm = C(); ds = ImageDraw.Draw(sm)
    for cx in (432, 568):
        ds.ellipse(B(cx - 54, 384, cx + 54, 438), fill=(78, 30, 70, 150))
    im.alpha_composite(sm.filter(ImageFilter.GaussianBlur(12 * S)))
    save(im, out_dir / "base.png")

    # ---------------- eyes ----------------
    def eyes(kind):
        im = C(); dd = ImageDraw.Draw(im)
        for cx, flip in ((432, 1), (568, -1)):
            k = kind
            if kind == "wink":
                k = "open" if cx < 500 else "closed"
            if k == "closed":
                dd.arc(B(cx - 42, 420, cx + 42, 470), 200, 340, fill=line, width=6 * S)
                dd.line(P((cx + 40 * flip, 440), (cx + 56 * flip, 432)), fill=line, width=4 * S)
                continue
            top = {"open": 410, "half": 436, "wide": 398}[k]
            dd.ellipse(B(cx - 42, top, cx + 42, 470), fill=(250, 246, 240, 255))
            ir = 22 if k != "wide" else 18
            dd.ellipse(B(cx - ir, max(top, 418), cx + ir, 468), fill=PAL["iris"])
            dd.ellipse(B(cx - 9, max(top, 432), cx + 9, 460), fill=sh(PAL["iris"], .3))
            dd.ellipse(B(cx - 15, max(top + 2, 422), cx - 3, max(top + 14, 434)), fill=(255, 255, 255, 240))
            dd.ellipse(B(cx + 6, 450, cx + 12, 456), fill=(255, 255, 255, 200))  # second sparkle
            dd.line(P((cx - 44, top + 16), (cx - 20, top), (cx + 22, top), (cx + 46, top + 10)), fill=line, width=7 * S, joint="curve")
            dd.line(P((cx + 44 * flip, top + 8), (cx + 64 * flip, top - 4)), fill=line, width=5 * S)  # wing
            for j in range(3):  # lashes
                lx = cx + flip * (20 + j * 9)
                dd.line(P((lx, top + 2), (lx + flip * 10, top - 10)), fill=line, width=3 * S)
            if k == "half":
                dd.chord(B(cx - 46, 400, cx + 46, 472), 180, 360, fill=(120, 60, 100, 255))
                dd.line(P((cx - 46, 437), (cx + 46, 437)), fill=line, width=7 * S)
        return im
    for k in ("open", "half", "closed", "wide", "wink"):
        save(eyes(k), out_dir / f"eyes_{k}.png")

    # ---------------- brows ----------------
    brows = {"neutral": [((390, 392), (472, 388)), ((528, 388), (610, 392))],
             "smug": [((390, 396), (472, 394)), ((528, 376), (610, 388))],
             "sweet": [((390, 388), (472, 384)), ((528, 384), (610, 388))],
             "scandalized": [((390, 372), (472, 362)), ((528, 362), (610, 372))],
             "angry": [((390, 380), (474, 402)), ((526, 402), (610, 380))]}
    for n, segs in brows.items():
        im = C(); dd = ImageDraw.Draw(im)
        for a, b in segs:
            dd.line(P(a, b), fill=sh(hair, 1.2), width=7 * S)
        save(im, out_dir / f"brows_{n}.png")

    # ---------------- mouths ----------------
    lip, dark = PAL["crimson"], (80, 20, 30, 255)
    def mouth(k):
        im = C(); dd = ImageDraw.Draw(im); cx, cy = 500, 574
        if k == "A":
            dd.ellipse(B(cx - 28, cy - 14, cx + 28, cy + 30), fill=dark, outline=lip, width=6 * S)
        elif k == "E":
            dd.rounded_rectangle(B(cx - 34, cy - 8, cx + 34, cy + 14), radius=10 * S, fill=dark, outline=lip, width=5 * S)
            dd.rectangle(B(cx - 26, cy - 5, cx + 26, cy), fill=(245, 242, 236, 255))
        elif k == "O":
            dd.ellipse(B(cx - 15, cy - 12, cx + 15, cy + 20), fill=dark, outline=lip, width=6 * S)
        elif k == "M":
            dd.ellipse(B(cx - 28, cy - 5, cx + 28, cy + 9), fill=lip)
        elif k == "rest_neutral_UNUSED":
            pass
        elif k == "rest_neutral":
            dd.chord(B(cx - 26, cy - 10, cx + 26, cy + 10), 0, 180, fill=lip); dd.chord(B(cx - 22, cy - 8, cx + 22, cy + 4), 180, 360, fill=lip)
            dd.ellipse(B(cx - 8, cy + 2, cx + 4, cy + 6), fill=(255, 190, 200, 200))
        elif k == "rest_smug":
            dd.polygon(P((cx - 24, cy + 2), (cx + 4, cy + 6), (cx + 30, cy - 8), (cx + 4, cy - 2)), fill=lip)
        elif k == "rest_sweet":
            dd.chord(B(cx - 30, cy - 20, cx + 30, cy + 12), 10, 170, fill=lip)
        elif k == "rest_scandalized":
            dd.ellipse(B(cx - 12, cy - 8, cx + 12, cy + 14), fill=dark, outline=lip, width=5 * S)
        elif k == "rest_angry":  # tight "bless your heart" smile
            dd.arc(B(cx - 32, cy - 22, cx + 32, cy + 8), 15, 165, fill=lip, width=7 * S)
        return im
    for k in ("A", "E", "O", "M", "rest_neutral", "rest_smug", "rest_sweet", "rest_scandalized", "rest_angry"):
        save(mouth(k), out_dir / f"mouth_{k}.png")

    # ---------------- front: curls framing face, magnolia ----------------
    im = C(); dd = ImageDraw.Draw(im)
    dd.chord(B(330, 160, 670, 470), 185, 355, fill=hair)
    dd.polygon(P((345, 330), (430, 245), (560, 238), (480, 300), (400, 360), (352, 420)), fill=hair)
    dd.arc(B(420, 180, 600, 300), 200, 330, fill=PAL["hair_hi"], width=6 * S)
    curl(dd, 342, 420, 8, -1, hair); curl(dd, 658, 420, 7, 1, hair)
    magnolia(dd, 360, 250, 58)
    save(im, out_dir / "front.png")

    # ---------------- extras ----------------
    im = C(); dd = ImageDraw.Draw(im)
    for cx in (408, 592):
        dd.ellipse(B(cx - 38, 490, cx + 38, 520), fill=(230, 100, 120, 110))
    save(im.filter(ImageFilter.GaussianBlur(6 * S)), out_dir / "extra_blush.png")
    im = C(); dd = ImageDraw.Draw(im)  # simmering temper: shadow over eyes + vein mark
    for k in range(12):
        a = int(70 * (1 - k / 12))
        dd.rectangle(B(345, 330 + k * 9, 655, 339 + k * 9), fill=(40, 10, 40, a))
    for a in range(4):
        x, y = 626 + (12 if a in (0, 3) else -12), 300 + (12 if a in (0, 1) else -12)
        dd.arc(B(x - 14, y - 14, x + 14, y + 14), 90 * a, 90 * a + 90, fill=PAL["crimson"], width=5 * S)
    save(im.filter(ImageFilter.GaussianBlur(10 * S)), out_dir / "extra_temper.png")
    im = C(); dd = ImageDraw.Draw(im)  # scandalized: gasp lines
    for x, y in ((300, 330), (285, 380), (700, 330), (715, 380)):
        dd.line(P((x, y), (x + (-22 if x < 500 else 22), y - 14)), fill=line, width=4 * S)
    save(im, out_dir / "extra_gasp.png")

    def fan(open_):
        im = C(); dd = ImageDraw.Draw(im)
        hx, hy = (770, 730) if open_ else (640, 960)  # open fan flicks up beside her face, clear of the mouth
        if open_:
            dd.pieslice(B(hx - 210, hy - 210, hx + 210, hy + 210), 200, 340, fill=PAL["gown"], outline=PAL["plum"], width=3 * S)
            for a in range(200, 341, 14):
                r = math.radians(a)
                dd.line(P((hx, hy), (hx + 205 * math.cos(r), hy + 205 * math.sin(r))), fill=PAL["plum"], width=2 * S)
            lace(dd, (hx - 180, hy - 190, hx + 180, hy - 60), random.Random(3), n=16, col=PAL["lace"])
            dd.arc(B(hx - 210, hy - 210, hx + 210, hy + 210), 200, 340, fill=PAL["crimson"], width=4 * S)
        else:
            dd.polygon(P((hx - 8, hy), (hx + 8, hy), (hx + 30, hy - 190), (hx + 6, hy - 196)), fill=PAL["gown"], outline=PAL["plum"])
        ex, ey = (hx + 25, 1130) if open_ else (760, 1240)  # elbow: forearm always connects hand to the arm
        arm_poly = P((hx - 30, hy + 30), (hx + 30, hy + 30), (ex + 35, ey), (ex - 35, ey + 10))
        dd.polygon(arm_poly, fill=sh(skin, .96))
        dd.polygon(arm_poly, fill=(16, 12, 16, 170))
        lace(dd, (min(hx, ex) - 20, hy + 40, max(hx, ex) + 30, ey), random.Random(5), n=6, col=PAL["lace"])
        dd.ellipse(B(hx - 34, hy - 26, hx + 34, hy + 30), fill=skin)  # gloved-look hand
        dd.rectangle(B(hx - 40, hy + 22, hx + 40, hy + 60), fill=sh(PAL["gown"], 1.4))  # lace cuff
        return im
    save(fan(True), out_dir / "extra_fan_open.png")
    save(fan(False), out_dir / "extra_fan_closed.png")

    rig = {"mode": "layers", "size": [LW, LH], "pivot": [500, 760],
           "expressions": {
               "neutral": {"eyes": "open", "brows": "neutral", "rest": "rest_neutral", "extra": ["fan_closed"]},
               "smug": {"eyes": "half", "brows": "smug", "rest": "rest_smug", "extra": ["fan_open"]},
               "sweet": {"eyes": "open", "brows": "sweet", "rest": "rest_sweet", "extra": ["blush", "fan_closed"]},
               "scandalized": {"eyes": "wide", "brows": "scandalized", "rest": "rest_scandalized", "extra": ["gasp", "fan_open"]},
               "angry": {"eyes": "half", "brows": "angry", "rest": "rest_angry", "extra": ["temper", "fan_closed"]}},
           "gestures": {"wink": {"eyes": "wink"}}}
    (out_dir / "rig.json").write_text(json.dumps(rig, indent=2))


if __name__ == "__main__":
    d = ASSETS / "rig" / "delphine"
    draw(d)
    print(d)
