"""Synthesize ORIGINAL SFX and a lo-fi music bed with numpy (owned, no credit needed)."""
import numpy as np
import soundfile as sf
from config import ASSETS, SR

rng = np.random.default_rng(11)


def env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)


def tone(f, dur, r=0.2, harm=(1, .3, .1)):
    t = np.arange(int(dur * SR)) / SR
    x = sum(h * np.sin(2 * np.pi * f * (i + 1) * t) for i, h in enumerate(harm))
    return x * env(len(t), r=r)


def norm(x, peak=0.8):
    return x / (np.abs(x).max() + 1e-9) * peak


def sfx():
    out = {}
    t = np.arange(int(.12 * SR)) / SR
    out["pop"] = np.sin(2 * np.pi * (900 - 5000 * t) * t) * env(len(t), r=.03)
    out["ding"] = tone(1318, .8, r=.25) + .6 * tone(1975, .8, r=.2)
    n = int(.45 * SR); noise = rng.standard_normal(n)
    k = np.linspace(0, 1, n); out["whoosh"] = np.convolve(noise, np.ones(40) / 40, "same") * np.sin(np.pi * k) ** 2
    t = np.arange(int(.35 * SR)) / SR
    out["thud"] = np.sin(2 * np.pi * (120 - 160 * t) * t) * env(len(t), r=.08)
    out["sparkle"] = sum(np.pad(tone(f, .25, r=.08), (int(i * .05 * SR), int(.5 * SR)))[:int(.5 * SR)]
                         for i, f in enumerate((1568, 2093, 2637, 3136)))
    beat = np.sin(2 * np.pi * 60 * t) * env(len(t), r=.06)
    out["heartbeat"] = np.concatenate([beat, np.zeros(int(.05 * SR)), beat * .7])
    out["cash"] = np.concatenate([tone(2093, .07, r=.03), tone(2637, .5, r=.15)])
    def square(f, dur, duty=.5):
        t = np.arange(int(dur * SR)) / SR
        return np.where((t * f) % 1 < duty, 1.0, -1.0) * env(len(t), a=.002, r=dur * .6)
    out["chip_up"] = np.concatenate([square(f, .05) for f in (523, 659, 784, 1046)])
    out["chip_down"] = np.concatenate([square(f, .06) for f in (784, 622, 494, 392)])
    out["chip_alarm"] = np.concatenate([square(f, .07, .25) for f in (880, 660) * 4])
    t = np.arange(int(.04 * SR)) / SR
    out["tick"] = np.sin(2 * np.pi * 2400 * t) * env(len(t), a=.0005, r=.006)
    for k, v in out.items():
        sf.write(ASSETS / "sfx" / f"{k}.wav", norm(v), SR)


def music(name, chords, bpm=78, bars=32, seed=1):
    r = np.random.default_rng(seed)
    beat = 60 / bpm; bar = 4 * beat
    total = int(bars * bar * SR) + SR
    mix = np.zeros(total)
    def add(x, at):
        i = int(at * SR); mix[i:i + len(x)] += x[:max(0, total - i)]
    for b in range(bars):
        ch = chords[b % len(chords)]
        t0 = b * bar
        for f in ch:  # soft pad (electric-piano like)
            add(.18 * tone(f, bar * 1.1, r=1.2, harm=(1, .5, .15, .05)), t0)
        add(.25 * tone(ch[0] / 2, bar, r=.6, harm=(1, .2)), t0)
        for q in range(4):
            if q in (0, 2):  # kick
                tt = np.arange(int(.25 * SR)) / SR
                add(.5 * np.sin(2 * np.pi * (110 - 140 * tt) * tt) * env(len(tt), r=.07), t0 + q * beat)
            else:  # snare-ish
                n = int(.18 * SR)
                add(.12 * r.standard_normal(n) * env(n, r=.04), t0 + q * beat)
            for e in (0, .5):  # hats with swing
                n = int(.05 * SR)
                add(.04 * r.standard_normal(n) * env(n, r=.01), t0 + (q + e + (.08 if e else 0)) * beat)
        mel = r.choice(ch) * 2
        add(.08 * tone(mel, beat * 1.5, r=.4), t0 + r.choice([1, 1.5, 2.5]) * beat)
    # gentle low-pass for warmth
    k = np.ones(6) / 6
    mix = np.convolve(mix, k, "same")
    sf.write(ASSETS / "music" / f"{name}.wav", norm(mix, .7), SR)


if __name__ == "__main__":
    (ASSETS / "sfx").mkdir(parents=True, exist_ok=True); (ASSETS / "music").mkdir(parents=True, exist_ok=True)
    sfx()
    Fm = (174.6, 207.7, 261.6); Db = (138.6, 174.6, 207.7); Eb = (155.6, 196.0, 233.1); Cm = (130.8, 155.6, 196.0)
    music("lofi_office", [Fm, Db, Eb, Cm], bpm=78, seed=1)
    Am = (110.0, 130.8, 164.8); Dm = (146.8, 174.6, 220.0); E7 = (164.8, 207.7, 246.9); F = (174.6, 220.0, 261.6)
    music("noir_night", [Am, Dm, F, E7], bpm=70, seed=4)
    print("ok")
