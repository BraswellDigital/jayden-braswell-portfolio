"""Map word timings to PNGtuber mouth shapes (rest, A, E, O, M).

Grapheme rules, not a full phoneme model: good enough for 5-shape lip sync.
"""
import re

_NUM = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five",
        "6": "six", "7": "seven", "8": "eight", "9": "nine", "$": "dollar", "%": "percent"}
# order matters: digraphs first
_RULES = [
    ("oo", "O"), ("ou", "O"), ("ow", "O"), ("oa", "O"), ("aw", "O"), ("au", "O"),
    ("ee", "E"), ("ea", "E"), ("ey", "E"), ("ie", "E"), ("ai", "E"), ("ay", "E"),
    ("a", "A"), ("e", "E"), ("i", "E"), ("o", "O"), ("u", "O"), ("w", "O"),
    ("m", "M"), ("b", "M"), ("p", "M"),
]


def _spell(word):
    w = "".join(_NUM.get(c, c) for c in word.lower())
    return re.sub(r"[^a-z]", "", w)


def word_to_visemes(word):
    w = _spell(word)
    if w.startswith("y"):
        w = w[1:]  # leading y is a consonant ("you", "yes")
    w = re.sub(r"(?<=[a-z])e$", "", w) if len(w) > 3 else w  # silent final e
    w = re.sub(r"y$", "e", w)  # final y sounds like ee ("money")
    out, i = [], 0
    while i < len(w):
        for pat, shape in _RULES:
            if w.startswith(pat, i):
                if not out or out[-1] != shape:
                    out.append(shape)
                i += len(pat)
                break
        else:
            i += 1
    if not out and w:
        out = ["A"]
    return out


def build_mouth_track(words, duration, fps, min_hold=2, gap_close=0.08):
    """words: [(text, start_s, end_s)] -> list of mouth shape per frame."""
    n = int(round(duration * fps))
    track = ["rest"] * n
    words = sorted(words, key=lambda w: w[1])
    for idx, (text, s, e) in enumerate(words):
        shapes = word_to_visemes(text) or ["A"]
        # bridge tiny gaps to the next word so the mouth does not snap shut
        if idx + 1 < len(words) and 0 < words[idx + 1][1] - e < gap_close:
            e = words[idx + 1][1]
        f0, f1 = int(s * fps), max(int(s * fps) + 1, int(round(e * fps)))
        span = max(1, f1 - f0)
        for k in range(span):
            f = f0 + k
            if 0 <= f < n:
                track[f] = shapes[min(len(shapes) - 1, k * len(shapes) // span)]
    return _enforce_min_hold(track, min_hold)


def _enforce_min_hold(track, min_hold):
    out = list(track)
    i = 0
    while i < len(out):
        j = i
        while j < len(out) and out[j] == out[i]:
            j += 1
        if j - i < min_hold and j < len(out):
            # extend the previous shape over this short run (or the next one at start)
            fill = out[i - 1] if i > 0 else out[j]
            for k in range(i, j):
                out[k] = fill
            i = max(0, i - 1)
            # restart scan from run start to merge correctly
            while i > 0 and out[i - 1] == out[i]:
                i -= 1
            continue
        i = j
    return out
