"""Tier A PNGtuber rig: composes layered PNGs (or VRoid screenshot sprites) per frame."""
import json
import math
import random
from functools import lru_cache
from pathlib import Path

from PIL import Image


class Rig:
    def __init__(self, rig_dir):
        self.dir = Path(rig_dir)
        self.cfg = json.loads((self.dir / "rig.json").read_text())
        self.mode = self.cfg.get("mode", "layers")
        self._img = {}

    def _load(self, name):
        if name not in self._img:
            p = self.dir / f"{name}.png"
            self._img[name] = Image.open(p).convert("RGBA") if p.exists() else None
        return self._img[name]

    @lru_cache(maxsize=512)
    def compose(self, emotion, eyes_state, mouth, fan=None, pad_bottom=160):
        """Composed character with the bottom row edge-extended so sway never shows a gap."""
        im = self._compose(emotion, eyes_state, mouth, fan)
        out = Image.new("RGBA", (im.width, im.height + pad_bottom), (0, 0, 0, 0))
        out.paste(im, (0, 0))
        out.paste(im.crop((0, im.height - 1, im.width, im.height)).resize((im.width, pad_bottom)), (0, im.height))
        return out

    def _compose(self, emotion, eyes_state, mouth, fan=None):
        """eyes_state: 'auto' | 'half' | 'closed'; mouth: rest/A/E/O/M."""
        ex = self.cfg["expressions"].get(emotion) or self.cfg["expressions"]["neutral"]
        if self.mode == "sprites":
            # VRoid screenshots: {emotion}_{mouth}.png, {emotion}_blink.png, fallback to neutral
            m = "rest" if mouth == "rest" else mouth
            names = ([f"{emotion}_blink"] if eyes_state == "closed" and m == "rest" else []) + \
                    [f"{emotion}_{m}", f"{emotion}_rest", f"neutral_{m}", "neutral_rest"]
            for n in names:
                im = self._load(n)
                if im is not None:
                    return im.resize(tuple(self.cfg["size"]), Image.LANCZOS) if list(im.size) != self.cfg["size"] else im
            raise FileNotFoundError(f"no sprite for {emotion}/{mouth} in {self.dir}")
        eyes = ex["eyes"] if eyes_state == "auto" else eyes_state
        if self._load(f"eyes_{eyes}") is None:
            eyes = ex["eyes"]
        extras = list(ex["extra"])
        if fan:  # gesture override: swap whichever fan layer the expression uses
            extras = [e for e in extras if not e.startswith("fan_")] + [f"fan_{fan}"]
        im = self._load("base").copy()
        layers = [f"eyes_{eyes}", f"brows_{ex['brows']}",
                  f"mouth_{ex['rest'] if mouth == 'rest' else mouth}", "front"] + [f"extra_{e}" for e in extras]
        for n in layers:
            li = self._load(n)
            if li is not None:
                im.alpha_composite(li)
        return im


def blink_schedule(duration, fps, seed=5):
    """Set of frame indexes -> 'half'/'closed' for natural blinks every 2.5-5 s."""
    rnd = random.Random(seed)
    out, t = {}, rnd.uniform(1.0, 2.5)
    while t < duration:
        f = int(t * fps)
        out[f] = "half"; out[f + 1] = "closed"; out[f + 2] = "closed"; out[f + 3] = "half"
        t += rnd.uniform(2.5, 5.0)
    return out


def emphasis_curve(times, t, attack=0.12, decay=0.55):
    """0..1 envelope peaking shortly after each emphasis time."""
    v = 0.0
    for e in times:
        dt = t - e
        if 0 <= dt < attack:
            v = max(v, dt / attack)
        elif attack <= dt < attack + decay:
            v = max(v, 0.5 * (1 + math.cos(math.pi * (dt - attack) / decay)))
    return v
