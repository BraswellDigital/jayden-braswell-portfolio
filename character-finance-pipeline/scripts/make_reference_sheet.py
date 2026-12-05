"""Delphine reference sheet: front pose + 4 expressions + wink + palette."""
import json
from PIL import Image, ImageDraw, ImageFont
from config import ASSETS, FONT_BOLD, FONT_REG, ROOT

d = ASSETS / "rig" / "delphine"
rig = json.loads((d / "rig.json").read_text())


def comp(e, eyes=None):
    im = Image.open(d / "base.png").copy()
    for f in [f"eyes_{eyes or e['eyes']}", f"brows_{e['brows']}", f"mouth_{e['rest']}", "front"] + [f"extra_{x}" for x in e["extra"]]:
        im.alpha_composite(Image.open(d / f"{f}.png"))
    return im


sheet = Image.new("RGB", (2400, 1500), (232, 226, 220)); dr = ImageDraw.Draw(sheet)
f1, f2, f3 = ImageFont.truetype(FONT_BOLD, 46), ImageFont.truetype(FONT_BOLD, 26), ImageFont.truetype(FONT_REG, 22)
dr.text((30, 20), "Miss Delphine Vane: reference sheet (2D guide for VRoid, original design)", font=f1, fill=(30, 16, 26))
front = comp(rig["expressions"]["smug"]).resize((800, 1040)); sheet.paste(front, (30, 100), front)
dr.text((300, 1150), "FRONT (smug, fan open)", font=f2, fill=(30, 16, 26))
for i, (k, lab) in enumerate({"neutral": "NEUTRAL", "sweet": "SWEET", "scandalized": "SCANDALIZED", "angry": "SIMMERING TEMPER"}.items()):
    im = comp(rig["expressions"][k]).crop((180, 60, 820, 1150)).resize((380, 647))
    x = 880 + i * 380; sheet.paste(im, (x, 100), im); dr.text((x + 20, 760), lab, font=f2, fill=(30, 16, 26))
w = comp(rig["expressions"]["sweet"], eyes="wink").crop((280, 160, 720, 700)).resize((260, 319)); sheet.paste(w, (880, 820), w)
dr.text((900, 1145), "WINK", font=f2, fill=(30, 16, 26))
notes = ["Adult woman, mid-30s. Glamorous, confident, eye-catching anime look.",
         "Black lace off-the-shoulder gown: sweetheart neckline, corset waist, curvy figure.",
         "Sheer black lace sleeves. Bare shoulders, cameo choker on a crimson ribbon.",
         "Dark hair in a voluminous updo, loose curls framing the face. White magnolia.",
         "Makeup: smoky plum eyes, winged liner, glossy crimson lips, beauty mark.",
         "Big bayou green-hazel eyes with double sparkle. Black lace fan. Waist-up framing."]
for j, n in enumerate(notes):
    dr.text((1170, 840 + j * 38), n, font=f3, fill=(40, 30, 36))
pal = [("black", "#100C10"), ("deep plum", "#4E1E46"), ("crimson", "#A3122E"), ("magnolia", "#F6ECD6"), ("bayou", "#406848"), ("hair", "#22161E")]
for j, (n, hx) in enumerate(pal):
    x = 880 + j * 252; c = tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))
    dr.rectangle([x, 1240, x + 70, 1310], fill=c, outline=(0, 0, 0))
    dr.text((x + 80, 1248), n, font=f3, fill=(30, 16, 26)); dr.text((x + 80, 1278), hx, font=f3, fill=(90, 80, 86))
out = ROOT / "docs" / "delphine" / "reference_sheet_delphine.png"
sheet.save(out); print(out)
