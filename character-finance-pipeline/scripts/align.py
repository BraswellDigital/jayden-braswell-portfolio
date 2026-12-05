"""Align Whisper word timings back onto the exact script words."""
import difflib
import re


def _norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def align_words(script_words, heard, total):
    """script_words: [str]; heard: [(word, start, end)] from Whisper.
    Returns [(script_word, start, end)] monotonic in time."""
    n = len(script_words)
    if n == 0:
        return []
    starts, ends = [None] * n, [None] * n
    if heard:
        a = [_norm(w) for w in script_words]
        b = [_norm(w) for w, _, _ in heard]
        sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                for k in range(i2 - i1):
                    starts[i1 + k] = heard[j1 + k][1]
                    ends[i1 + k] = heard[j1 + k][2]
            elif tag == "replace":
                # spread the heard span evenly over the script words
                s, e = heard[j1][1], heard[j2 - 1][2]
                cnt = i2 - i1
                for k in range(cnt):
                    starts[i1 + k] = s + (e - s) * k / cnt
                    ends[i1 + k] = s + (e - s) * (k + 1) / cnt
    # interpolate anything unmatched between known neighbours
    known = [i for i in range(n) if starts[i] is not None]
    i = 0
    while i < n:
        if starts[i] is not None:
            i += 1
            continue
        j = i
        while j < n and starts[j] is None:
            j += 1
        left = ends[i - 1] if i > 0 else 0.0
        right = starts[j] if j < n else total
        cnt = j - i
        for k in range(cnt):
            starts[i + k] = left + (right - left) * k / cnt
            ends[i + k] = left + (right - left) * (k + 1) / cnt
        i = j
    # force monotonic
    t = 0.0
    out = []
    for w, s, e in zip(script_words, starts, ends):
        s = max(s, t)
        e = max(e, s + 0.01)
        out.append((w, round(s, 4), round(e, 4)))
        t = e
    return out
