"""Still preview: Blender scene plate + 2D Delphine + retro HUD + dialog + CRT."""
import sys
from PIL import Image, ImageDraw
import hud_retro as R
import layout as L
from config import ASSETS, ROOT, W, H
from rig import Rig

plate = Image.open(sys.argv[1]).convert("RGBA").resize((W, H))
rig = Rig(ASSETS / "rig" / "delphine")
ch = rig.compose("smug", "auto", "E")
cs = L.CHAR_SCALE
ch = ch.resize((int(ch.width * cs), int(ch.height * cs)))
plate.alpha_composite(ch, (540 - int(500 * cs), L.CHAR_TOP))
ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
vals = {"TRUST": (0.45, 0.3, -0.15), "TEMPER": (1.0, None, 0), "SAVINGS": (0.3, None, 0)}
R.draw_hud(d, ["TRUST", "TEMPER", "SAVINGS"], vals, 3.0, 5, "MISS DELPHINE")
words = [{"w": w, "s": i * .3, "e": i * .3 + .3} for i, w in enumerate("HOW much on DoorDash, sugar?".split())]
R.draw_dialog(d, {"words": words}, 0.35, {"doordash,", "doordash"}, 5)
# top hook line in pixel font
hook = "BLESS YOUR HEART"
s = R.fit_size(hook, R.PIXEL, 860, (48, 40, 32))
R.frame_box(d, (L.CX - 440, 270, L.CX + 440, 380))
d.text((L.CX, 325), hook, font=R.font(R.PIXEL, s), fill=(255, 226, 160, 255), anchor="mm")
plate.alpha_composite(R.crt(ov))
out = ROOT / "docs" / "delphine" / "hud_preview.png"
plate.convert("RGB").save(out); print(out)
