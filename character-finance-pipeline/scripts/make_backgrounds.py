"""Render ORIGINAL background plates (owned, no license needed). 10% oversize for camera push."""
import random
from PIL import Image, ImageDraw, ImageFilter
from config import ASSETS, W, H

BW, BH = int(W * 1.1), int(H * 1.1)


def grad(top, bottom):
    im = Image.new("RGB", (BW, BH))
    d = ImageDraw.Draw(im)
    for y in range(BH):
        t = y / BH
        d.line([(0, y), (BW, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return im


def skyline(d, rnd, x0, x1, base, hmin, hmax, body, lit, wins=True):
    x = x0
    while x < x1:
        bw = rnd.randint(60, 150); bh = rnd.randint(hmin, hmax)
        d.rectangle([x, base - bh, x + bw, base], fill=body)
        if wins:
            for wy in range(base - bh + 14, base - 10, 22):
                for wx in range(x + 10, x + bw - 12, 18):
                    if rnd.random() < 0.38:
                        d.rectangle([wx, wy, wx + 8, wy + 12], fill=lit)
        x += bw + rnd.randint(4, 20)


def citynight():
    rnd = random.Random(7)
    im = grad((10, 12, 30), (40, 20, 50))
    d = ImageDraw.Draw(im)
    skyline(d, rnd, -20, BW, int(BH * 0.78), 300, 900, (16, 18, 34), (255, 200, 120))
    skyline(d, rnd, -40, BW, BH, 400, 1100, (10, 10, 20), (120, 220, 255))
    im = im.filter(ImageFilter.GaussianBlur(5))
    glow = Image.new("RGBA", (BW, BH), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    for _ in range(40):
        r = rnd.randint(20, 70); x = rnd.randint(0, BW); y = rnd.randint(int(BH * .3), BH)
        g.ellipse([x - r, y - r, x + r, y + r], fill=rnd.choice([(255, 170, 90, 60), (120, 200, 255, 50), (220, 80, 140, 50)]))
    im = Image.alpha_composite(im.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(8)))
    return im.convert("RGB")


def office():
    rnd = random.Random(3)
    im = grad((70, 56, 64), (40, 32, 40))
    d = ImageDraw.Draw(im)
    # window with dusk city
    wx0, wy0, wx1, wy1 = 80, 160, BW - 80, int(BH * .62)
    win = grad((60, 70, 120), (210, 120, 110)).crop((0, 0, wx1 - wx0, wy1 - wy0))
    wd = ImageDraw.Draw(win)
    skyline(wd, rnd, -10, wx1 - wx0, wy1 - wy0, 200, 700, (40, 34, 58), (255, 214, 150))
    im.paste(win, (wx0, wy0))
    for x in range(wx0, wx1 + 1, (wx1 - wx0) // 3):
        d.rectangle([x - 8, wy0, x + 8, wy1], fill=(30, 26, 32))
    d.rectangle([wx0 - 8, wy0 - 8, wx1 + 8, wy0 + 8], fill=(30, 26, 32))
    d.rectangle([wx0 - 8, wy1 - 8, wx1 + 8, wy1 + 14], fill=(30, 26, 32))
    # bookshelf right, plant left
    d.rectangle([BW - 300, int(BH * .58), BW, BH], fill=(58, 40, 34))
    for sy in range(int(BH * .6), BH, 150):
        d.rectangle([BW - 300, sy, BW, sy + 12], fill=(40, 28, 24))
        bx = BW - 290
        while bx < BW - 20:
            bw = rnd.randint(18, 36)
            d.rectangle([bx, sy - rnd.randint(80, 130), bx + bw, sy], fill=rnd.choice([(120, 40, 50), (40, 70, 90), (180, 150, 90), (70, 90, 60)]))
            bx += bw + 3
    d.polygon([(90, BH), (250, BH), (230, int(BH * .8)), (110, int(BH * .8))], fill=(150, 90, 70))
    for i in range(14):
        a = rnd.uniform(-1.2, 1.2)
        x, y = 170 + int(a * 120), int(BH * .8) - rnd.randint(80, 330)
        d.ellipse([x - 40, y - 18, x + 40, y + 18], fill=(50, 110 + rnd.randint(0, 40), 60))
    # desk
    d.rectangle([0, int(BH * .9), BW, BH], fill=(84, 58, 46))
    d.rectangle([0, int(BH * .9), BW, int(BH * .9) + 14], fill=(120, 86, 66))
    return im.filter(ImageFilter.GaussianBlur(6))


if __name__ == "__main__":
    (ASSETS / "bg").mkdir(parents=True, exist_ok=True)
    citynight().save(ASSETS / "bg" / "citynight.png")
    office().save(ASSETS / "bg" / "office.png")
    print("ok")
