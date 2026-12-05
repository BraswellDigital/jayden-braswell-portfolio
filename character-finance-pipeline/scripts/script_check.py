"""Validate a script JSON: length, NFA, banned claims, tags, sources, CTA honesty."""
import json
import re
import sys
from pathlib import Path

from config import EMOTIONS, GESTURES, ROOT

MIN_WORDS, MAX_WORDS = 90, 120

BANNED = [
    r"\bguarantee(d|s)?\b", r"\brisk[- ]?free\b", r"\bdouble your money\b", r"\bget rich\b",
    r"\bpassive income\b", r"\b(earn|make)\s+\$?\d[\d,]*(k)?\s*(a|per|/)\s*(day|week|month)\b",
    r"\bcan'?t lose\b", r"\bto the moon\b|\bmoons?\b", r"\bape (in|into)\b",
    r"\b[Bb]uy\s+\$?[A-Z]{2,5}\b", r"\$[A-Z]{2,5}\b", r"\b(buy|sell|short)\s+(this|these)\s+(stock|coin|token)s?\b",
    r"\bmoney method\b", r"\bsecret (method|system)\b", r"\bquit your job\b",
    r"\b(bitcoin|btc|ethereum|eth|solana|dogecoin|xrp)\b.*\b(buy|pump|moon)\b",
]
RESOURCE_CTA = re.compile(r"\bcomment\b.*\b(send|dm)\b", re.I)


def words(s):
    return [w for w in re.split(r"\s+", s.strip()) if re.search(r"[A-Za-z0-9]", w)]


def check_script(script):
    errs = []
    lines = script.get("lines", [])
    if not lines:
        return ["no lines"]
    n = sum(len(words(l["text"])) for l in lines)
    if not MIN_WORDS <= n <= MAX_WORDS:
        errs.append(f"word count {n} outside {MIN_WORDS}-{MAX_WORDS}")
    if "not financial advice" not in lines[-1]["text"].lower():
        errs.append("last line must say 'Not financial advice.'")
    for i, l in enumerate(lines):
        if l.get("emotion") not in EMOTIONS:
            errs.append(f"line {i}: bad emotion {l.get('emotion')!r}")
        if l.get("gesture") and l["gesture"] not in GESTURES:
            errs.append(f"line {i}: bad gesture {l['gesture']!r}")
        for k in l.get("keywords", []):
            if k.lower() not in l["text"].lower():
                errs.append(f"line {i}: keyword {k!r} not in line")
        if l.get("context") != "warning":
            for pat in BANNED:
                flags = 0 if "[A-Z]{2,5}" in pat else re.I
                if re.search(pat, l["text"], flags):
                    errs.append(f"line {i}: banned claim /{pat}/")
    cta = " ".join(l["text"] for l in lines[-2:])
    if RESOURCE_CTA.search(cta):
        res = script.get("resource_path")
        if not res or not (ROOT / res).exists():
            errs.append("resource CTA used but resource_path does not exist")
    if not script.get("sources"):
        errs.append("no sources listed")
    if not script.get("hook_text"):
        errs.append("missing hook_text")
    if "\u2014" in json.dumps(script, ensure_ascii=False):
        errs.append("em dash found (house style)")
    return errs


if __name__ == "__main__":
    bad = 0
    for p in sys.argv[1:]:
        e = check_script(json.loads(Path(p).read_text()))
        n = sum(len(words(l["text"])) for l in json.loads(Path(p).read_text())["lines"])
        print(("PASS " if not e else "FAIL ") + f"{p} ({n} words)")
        for x in e:
            print("   -", x)
        bad += bool(e)
    sys.exit(1 if bad else 0)
