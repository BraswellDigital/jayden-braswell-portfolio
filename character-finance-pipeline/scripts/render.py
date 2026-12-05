"""Render one finance script JSON into a finished 9:16 video + QC sheet + caption pack.

    .venv/bin/python scripts/render.py scripts_in/01_emergency_fund.json [--persona vesper]
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

import hud_retro as R
import layout as L
from config import ASSETS, FONT_BOLD, FONT_REG, FPS, H, MAX_SECONDS, OUT, ROOT, SR, TARGET_BYTES, W, WORK
from encode import two_pass_encode
from rig import Rig, blink_schedule, emphasis_curve
from script_check import check_script
from timing import build_timeline, whisper_words
from tts import synth_lines

TAIL = 1.6          # silence after the last line (end card stays up)
NFA_SECONDS = 3.2   # end card duration
BAR_COLORS = {"AFFECTION": (255, 92, 150), "SAVINGS": (90, 220, 130), "DEBT": (255, 90, 80),
              "CREDIT SCORE": (90, 170, 255), "SECURITY": (255, 200, 70), "TRUST": (190, 140, 255)}


# ---------------------------------------------------------------- audio
def mix_audio(voice, spans, script, persona, duration, hud=None, scene=None):
    n = int(duration * SR)
    out = np.zeros(n, np.float32)
    v = voice[:n]
    out[:len(v)] += v * 0.95
    mus_path = ASSETS / "music" / (script.get("music") or persona.get("music", "lofi_office")) 
    mus_path = mus_path.with_suffix(".wav")
    mus, _ = sf.read(mus_path, dtype="float32")
    mus = np.tile(mus, int(np.ceil(n / len(mus))))[:n]
    # duck music under voice
    active = np.zeros(n, np.float32)
    for s, e in spans:
        active[int(s * SR):int(e * SR)] = 1
    k = int(0.25 * SR)
    active = np.convolve(active, np.ones(k) / k, "same")
    gain = 0.16 - 0.09 * active
    fade = np.ones(n, np.float32)
    fi, fo = int(0.6 * SR), int(1.4 * SR)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    out += mus * gain * fade
    for i, l in enumerate(script["lines"]):
        name = l.get("sfx")
        if name:
            fx, _ = sf.read(ASSETS / "sfx" / f"{name}.wav", dtype="float32")
            at = max(0, int((spans[i][0] - 0.12) * SR))
            seg = fx[:max(0, n - at)] * 0.35
            out[at:at + len(seg)] += seg
    def add(name, at_s, g):
        fx, _ = sf.read(ASSETS / "sfx" / f"{name}.wav", dtype="float32")
        at = max(0, int(at_s * SR)); seg = fx[:max(0, n - at)] * g
        out[at:at + len(seg)] += seg
    if hud is not None and persona.get("hud_style") == "retro":
        for b, ks in hud.keys.items():
            for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
                bad = (v1 > v0) if b in ("TEMPER", "DEBT") else (v1 < v0)
                if b == "TEMPER" and v1 >= 0.95:
                    add("chip_alarm", t1, 0.2)
                elif v1 != v0:
                    add("chip_down" if bad else "chip_up", t1, 0.16)
    if scene == "parlor":
        for ts in np.arange(0.5, duration, 1.0):
            add("tick", ts, 0.10)
    peak = np.abs(out).max()
    if peak > 0.98:
        out *= 0.98 / peak
    return out


# ---------------------------------------------------------------- drawing helpers
def text_stroke(d, xy, text, size, fill, stroke=(10, 8, 14), sw=L.STROKE, anchor="la", font_path=FONT_BOLD):
    d.text(xy, text, font=L.font(size, font_path), fill=fill, stroke_width=sw, stroke_fill=stroke, anchor=anchor)


def heart(d, cx, cy, r, fill, outline=(255, 255, 255)):
    pts = []
    for k in range(60):
        t = 2 * math.pi * k / 60
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * r / 16, cy + y * r / 16))
    d.polygon(pts, fill=fill, outline=outline, width=4)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class HudState:
    """Animated bar values keyed off line starts."""

    def __init__(self, script, spans):
        self.bars = script.get("hud_bars", ["AFFECTION", "SAVINGS"])
        start = script.get("hud_start", {})
        self.keys = {b: [(0.0, start.get(b, 0.5))] for b in self.bars}
        for i, l in enumerate(script["lines"]):
            for b, v in (l.get("hud") or {}).items():
                if b in self.keys:
                    self.keys[b].append((spans[i][0] + 0.15, v))

    def value(self, bar, t, dur=0.6):
        ks = self.keys[bar]
        val = ks[0][1]
        delta_t, delta = None, 0
        for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
            if t >= t1:
                val = v1
                if t - t1 < 1.0:
                    delta_t, delta = t - t1, v1 - v0
            if t1 <= t < t1 + dur:
                val = v0 + (v1 - v0) * ease((t - t1) / dur)
        return val, delta_t, delta


def draw_hud(d, hud, t, persona, alpha=1.0):
    box = L.hud_panel_box(len(hud.bars))
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=22, fill=(14, 10, 22, int(170 * alpha)), outline=(255, 255, 255, int(90 * alpha)), width=3)
    d.text((x0 + 22, y0 + 14), f"♥ {persona['name'].upper()}", font=L.font(34), fill=(255, 220, 235, int(255 * alpha)))
    ax = x0 + 22 + L.font(34).getlength(f"♥ {persona['name'].upper()}") + 16
    arch = persona["archetype"].upper()
    if ax + L.font(20, FONT_REG).getlength(arch) <= x1 - 18:  # only if it fits inside the panel
        d.text((ax, y0 + 24), arch, font=L.font(20, FONT_REG), fill=(220, 210, 230, int(220 * alpha)))
    for i, b in enumerate(hud.bars):
        v, dt, delta = hud.value(b, t)
        by = y0 + 64 + 62 * i
        col = BAR_COLORS.get(b, (240, 240, 240))
        d.text((x0 + 22, by + 8), b, font=L.font(24), fill=(255, 255, 255, int(255 * alpha)))
        bx0, bx1 = x0 + 210, x1 - 90
        d.rounded_rectangle((bx0, by + 6, bx1, by + 38), radius=14, fill=(255, 255, 255, int(40 * alpha)))
        fw = int((bx1 - bx0) * max(0.0, min(1.0, v)))
        if fw > 10:
            d.rounded_rectangle((bx0, by + 6, bx0 + fw, by + 38), radius=14, fill=col + (int(255 * alpha),))
            d.rounded_rectangle((bx0 + 6, by + 10, bx0 + max(12, fw - 6), by + 18), radius=4, fill=(255, 255, 255, int(70 * alpha)))
        label = f"{int(300 + 550 * v)}" if b == "CREDIT SCORE" else f"{int(round(v * 100))}%"
        d.text((bx1 + 12, by + 8), label, font=L.font(24), fill=(255, 255, 255, int(255 * alpha)))
        if dt is not None and delta:
            pop = f"+{int(round(delta*100))}" if delta > 0 else f"{int(round(delta*100))}"
            if b == "CREDIT SCORE":
                pop = f"+{int(round(delta*550))}" if delta > 0 else f"{int(round(delta*550))}"
            a = int(255 * (1 - dt) * alpha)
            d.text((bx0 + fw - 10, by - 18 - 30 * dt), pop, font=L.font(30), fill=col + (a,),
                   stroke_width=4, stroke_fill=(0, 0, 0, a))


def draw_hook(d, script):
    lines, size, box = L.fit_hook(script["hook_text"])
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0 - 24, y0 - 10, x1 + 24, y1 + 10), radius=20, fill=(12, 8, 18, 190))
    lh = int(size * 1.18)
    for i, ln in enumerate(lines):
        text_stroke(d, (L.CX, y0 + i * lh + lh // 2), ln, size, (255, 236, 120), sw=5, anchor="mm")


def draw_caption(d, timeline, chunks, t, keywords):
    for ch in chunks:
        if ch["s"] <= t < ch["e"]:
            words = [w["w"] for w in ch["words"]]
            box, size = L.fit_caption(words)
            x = box[0]
            fnt = L.font(size)
            space = fnt.getlength(" ")
            # pop-in
            for w in ch["words"]:
                bare = w["w"].strip(".,!?;:\"'()").lower()
                if w["s"] <= t < w["e"] + 0.05:
                    col = (255, 120, 190)
                elif bare in keywords:
                    col = (255, 214, 64)
                else:
                    col = (255, 255, 255)
                text_stroke(d, (x, L.CAPTION_CY), w["w"], size, col, anchor="lm")
                x += fnt.getlength(w["w"]) + space
            return


def draw_vote(d, vote):
    x0, y0, x1, y1 = L.vote_box()
    d.rounded_rectangle((x0, y0, x1, y1), radius=26, fill=(14, 10, 22, 200), outline=(255, 255, 255, 120), width=3)
    text_stroke(d, (L.CX, y0 + 42), vote.get("prompt", "WHICH ONE ARE YOU?"), 40, (255, 255, 255), sw=4, anchor="mm")
    mid = (x0 + x1) // 2
    for side, opt in (("a", vote["a"]), ("b", vote["b"])):
        cx = (x0 + mid) // 2 if side == "a" else (mid + x1) // 2
        col = (20, 18, 24) if opt["color"] == "black" else (60, 140, 255)
        heart(d, cx, y0 + 125, 46, col)
        text_stroke(d, (cx, y0 + 205), opt["label"], 38, (255, 255, 255), sw=4, anchor="mm")
    text_stroke(d, (mid, y0 + 125), "OR", 36, (255, 214, 64), sw=4, anchor="mm")


def draw_nfa(d, alpha):
    x0, y0, x1, y1 = L.nfa_box()
    d.rounded_rectangle((x0, y0, x1, y1), radius=20, fill=(150, 20, 40, int(230 * alpha)), outline=(255, 255, 255, int(200 * alpha)), width=3)
    d.text((L.CX, (y0 + y1) // 2), "Not financial advice.", font=L.font(50), fill=(255, 255, 255, int(255 * alpha)), anchor="mm")


# ---------------------------------------------------------------- main render
def caption_chunks(timeline):
    chunks, by_line = [], {}
    for w in timeline["words"]:
        by_line.setdefault(w["line"], []).append(w)
    for li, ws in sorted(by_line.items()):
        for c in L.chunk_words([w["w"] for w in ws]):
            part, ws = ws[:len(c)], ws[len(c):]
            chunks.append({"words": part, "s": part[0]["s"], "e": part[-1]["e"]})
    for a, b in zip(chunks, chunks[1:]):
        if b["s"] - a["e"] < 0.6:
            a["e"] = b["s"]  # no flicker between chunks
        else:
            a["e"] += 0.3
    if chunks:
        chunks[-1]["e"] += 0.6
    return chunks


def render(script_path, persona_key=None, keep_work=True, tier="a"):
    t_start = time.time()
    script = json.loads(Path(script_path).read_text())
    errs = check_script(script)
    if errs:
        sys.exit("script check failed:\n  " + "\n  ".join(errs))
    personas = json.loads((ROOT / "personas.json").read_text())
    pkey = persona_key or script.get("persona", "vesper")
    persona = personas[pkey]
    sid = script["id"]
    work = WORK / sid; work.mkdir(parents=True, exist_ok=True)
    out_dir = OUT / sid; out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[{sid}] voice ({persona['voice']})")
    voice, spans, backend = synth_lines(script["lines"], persona)
    sf.write(work / "voice.wav", voice, SR)
    duration = round(len(voice) / SR + TAIL, 2)
    if duration > MAX_SECONDS:
        raise ValueError(f"too long: {duration:.1f}s (max {MAX_SECONDS}); trim the script")

    print(f"[{sid}] whisper timings")
    heard = whisper_words(work / "voice.wav")
    tl = build_timeline(script["lines"], spans, heard, duration, FPS)
    tl["persona"] = pkey
    blinks = blink_schedule(duration, FPS, seed=sum(map(ord, sid)))
    keywords = {k.lower() for l in script["lines"] for k in l.get("keywords", [])}
    emph_times = [w["s"] for w in tl["words"] if w["w"].strip(".,!?;:\"'()").lower() in keywords]
    gestures = []
    for i, l in enumerate(script["lines"]):
        g = l.get("gesture")
        if g:
            s0, e0 = spans[i]
            gestures.append([g, s0 + 0.2, min(e0, s0 + {"wink": 0.6, "fan": 1.0}.get(g, e0 - s0))])
    tl.update({"blinks": {str(k): v for k, v in blinks.items()}, "emphasis": emph_times, "gestures": gestures})
    (work / "timeline.json").write_text(json.dumps(tl))
    hud = HudState(script, spans)
    bg_name = script.get("background") or persona.get("background", "office")

    mix = mix_audio(voice, spans, script, persona, duration, hud=hud, scene=bg_name)
    sf.write(work / "mix.wav", mix, SR)

    rig_dir = ASSETS / "rig" / persona.get("rig", pkey)
    rig = Rig(rig_dir)
    chunks = caption_chunks(tl)
    vote = script.get("vote")
    vote_span = None
    if vote:
        li = vote["line"]
        vote_span = (spans[li][0], (spans[li + 1][0] if li + 1 < len(spans) else duration))
    nfa_from = duration - NFA_SECONDS

    retro = persona.get("hud_style") == "retro"
    tierb_dir = None
    if tier == "b":
        vrm = ROOT / persona.get("vrm", "")
        if not vrm.is_file():
            vrm = ROOT / persona["vrm_test"]
            print(f"[{sid}] WARNING: {persona.get('vrm')} not found, using TEST model {vrm.name} (not for posting)")
        tierb_dir = work / "tierb"
        print(f"[{sid}] Tier B: Blender rendering {len(tl['mouth'])} frames")
        subprocess.run(["/Applications/Blender.app/Contents/MacOS/Blender", "-b", "-P",
                        str(ROOT / "scripts" / "blender" / "tier_b_render.py"), "--",
                        "--scene", str(ASSETS / "scenes" / f"{bg_name}.blend"), "--vrm", str(vrm),
                        "--timeline", str(work / "timeline.json"), "--out", str(tierb_dir)],
                       check=True, stdout=subprocess.DEVNULL)
    plate = Image.open(ASSETS / "bg" / f"{bg_name}.png").convert("RGB")
    BW, BH = plate.size
    piv = rig.cfg["pivot"]
    cs = L.CHAR_SCALE

    master = work / "master.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(work / "mix.wav"),
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", str(master)], stdin=subprocess.PIPE)
    n = len(tl["mouth"])
    print(f"[{sid}] rendering {n} frames")
    for f in range(n):
        t = f / FPS
        # background slow push
        s = 1.0 - 0.07 * (t / duration)
        cw, ch = int(W * 1.1 * s), int(H * 1.1 * s)
        bx, by = (BW - cw) // 2, (BH - ch) // 2
        if tierb_dir is not None:
            frame = Image.open(tierb_dir / f"f_{f + 1:04d}.png").convert("RGBA").resize((W, H))
        else:
            frame = plate.crop((bx, by, bx + cw, by + ch)).resize((W, H), Image.BILINEAR).convert("RGBA")
        emo = tl["emotion"][f]
        g_now = {g for g, gs, ge in gestures if gs <= t < ge}
        eyes = blinks.get(f, "auto")
        if eyes == "half" and rig.cfg["expressions"].get(emo, {}).get("eyes") == "half":
            eyes = "closed"
        mouth = tl["mouth"][f]
        if "wink" in g_now:
            eyes = "wink"
        img = rig.compose(emo, eyes, mouth, "open" if "fan" in g_now else None)
        emph = emphasis_curve(emph_times, t)
        angle = 1.4 * math.sin(2 * math.pi * t / 4.3) + 4.0 * emph
        bob = 7 * math.sin(2 * math.pi * t / 2.7)
        scale = cs * (1 + 0.012 * emph)
        cw2, ch2 = int(img.width * scale), int(img.height * scale)
        im2 = img.resize((cw2, ch2), Image.BILINEAR).rotate(angle, resample=Image.BILINEAR,
                                                             center=(piv[0] * scale, piv[1] * scale))
        px = 540 - int(piv[0] * scale)
        py = L.CHAR_TOP + int(bob) - int((scale - cs) * piv[1])
        if tierb_dir is None:
            frame.alpha_composite(im2, (max(0, px), max(0, py)))
        # overlays
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        in_vote = vote_span and vote_span[0] - 0.2 <= t < vote_span[1] + 0.8
        if retro:
            R.draw_hook(d, script["hook_text"])
            if t >= nfa_from:
                R.draw_nfa(d, ease((t - nfa_from) / 0.3))
            elif in_vote:
                R.draw_vote(d, vote)
            else:
                R.draw_hud(d, hud.bars, {b: hud.value(b, t) for b in hud.bars}, t, f,
                           persona.get("hud_name", persona["name"].upper()))
            cur = next((c for c in chunks if c["s"] <= t < c["e"]), None)
            R.draw_dialog(d, cur, t, keywords, f)
            frame.alpha_composite(R.crt(ov))
        else:
            draw_hook(d, script)
            if t >= nfa_from:
                draw_nfa(d, ease((t - nfa_from) / 0.3))
            elif in_vote:
                draw_vote(d, vote)
            else:
                draw_hud(d, hud, t, persona)
            draw_caption(d, tl, chunks, t, keywords)
            frame.alpha_composite(ov)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg master encode failed")

    final = out_dir / f"{sid}.mp4"
    print(f"[{sid}] two-pass encode to <= {TARGET_BYTES} bytes")
    two_pass_encode(master, final, TARGET_BYTES, work)
    qc_sheet(final, out_dir / f"{sid}_qc.jpg", duration)
    write_caption_pack(script, persona, out_dir, duration, backend,
                       model_credit="Model: Seed-san by VirtualCast, Inc. (VRM Public License 1.0)" if tier == "b" and not (ROOT / persona.get("vrm", "x")).is_file() else None)
    shutil.copy(script_path, out_dir / "script.json")
    size = final.stat().st_size
    print(f"[{sid}] done: {final} {duration:.1f}s {size/1e6:.2f} MB in {time.time()-t_start:.0f}s")
    return final


def qc_sheet(video, out, duration):
    tmp = []
    for i, at in enumerate((duration * 0.12, duration * 0.5, duration - 1.0)):
        p = out.parent / f".qc{i}.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(video),
                        "-frames:v", "1", "-vf", "scale=540:960", str(p)], check=True)
        tmp.append(p)
    ims = [Image.open(p) for p in tmp]
    sheet = Image.new("RGB", (540 * 3 + 40, 960 + 20), (30, 30, 30))
    for i, im in enumerate(ims):
        sheet.paste(im, (10 + i * 550, 10))
    sheet.save(out, quality=88)
    for p in tmp:
        p.unlink()  # temp frames written by this function


def write_caption_pack(script, persona, out_dir, duration, backend, model_credit=None):
    cap = script["caption"]
    tags = ["#personalfinance", "#moneytips", "#budgeting", "#anime"] + script.get("hashtags", [])
    tags = list(dict.fromkeys(tags))[:8]
    credits = ("Credits: character, music and SFX are original (made in-house). "
               f"Voice: AI ({'Kokoro TTS, Apache-2.0' if backend == 'kokoro' else 'ElevenLabs'}).")
    if model_credit:
        credits += " " + model_credit
    nfa = "Not financial advice. General education only. AI voice."
    body = f"{cap}\n\n{credits}\n{nfa}\n\n{' '.join(tags)}"
    title = script.get("shorts_title", script["hook_text"])[:90]
    md = f"""# Caption pack: {script['id']}

Length: {duration:.1f}s. Persona: {persona['name']}. Voice backend: {backend}.

## Caption (copy-paste, all platforms)

```
{body}
```

## YouTube Shorts title

```
{title} #shorts
```

## Posting notes

- **AI label ON before posting.** TikTok: "AI-generated content" toggle under More options. Instagram Reels: "AI info" / "Made with AI" label in Advanced settings. YouTube Shorts: answer "Yes" to "Altered or synthetic content" in the upload flow.
- Bio on every account must say "AI voice".
- Post only to the dedicated character accounts.
- TikTok: post natively, add the caption above, pick an on-trend low-volume sound only if you mute it under the original audio. Pin a comment asking the vote or the question in the video.
- Reels: share to feed on, cover frame = first second (hook visible). Topic tags go in the caption.
- Shorts: title above, caption in description, set "Not made for kids".
- Reply to the first 10 comments in character within the first hour.
"""
    (out_dir / "caption.md").write_text(md)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("scripts", nargs="+")
    ap.add_argument("--persona")
    ap.add_argument("--tier", choices=["a", "b"], default="a")
    a = ap.parse_args()
    failed = []
    for s in a.scripts:
        try:
            render(s, a.persona, tier=a.tier)
        except (ValueError, SystemExit) as e:  # keep going; report at the end
            print(f"FAILED {s}: {e}")
            failed.append(s)
    if failed:
        sys.exit(f"{len(failed)} failed: {failed}")
