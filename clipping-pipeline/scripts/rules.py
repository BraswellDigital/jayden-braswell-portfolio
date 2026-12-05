#!/usr/bin/env python3
"""Campaign rule checks and the one-clip-one-campaign guard (v4).

check_post(campaign_id, caption, overlay_texts, platform, meta) -> list of violations ([] = OK)
assign(clip_id, campaign_id, vod_id, start_s, end_s) -> records the clip in state/assignments.csv,
    raises GuardError if the clip (or an overlapping moment of the same VOD) already belongs to another
    campaign, or if an overlapping moment is already assigned under a different clip id (a repost).
check_hook(hook, kind, source_line, transcript) -> violations; hooks must come from the transcript.

CLI:  rules.py assign <clip_id> <campaign> <vod_id> <start_s> <end_s> [--replaces <old_clip_id>]   (run before posting; refuses duplicates)
      rules.py check <campaign> <platform> <caption> <duration> <vod_id> <start> <end> [overlay text ...]
"""
import csv, difflib, json, pathlib, re, sys

V4 = pathlib.Path(__file__).resolve().parents[1]
RULES = V4 / "rules"
LEDGER = V4 / "state" / "assignments.csv"
JAPANESE = re.compile("[\u3040-\u30ff\u31f0-\u31ff\uff66-\uff9f]")   # hiragana, katakana
DASHES = ("\u2014", "\u2013")                           # em and en dash
MAX_HOOK_WORDS = 12


class GuardError(Exception):
    pass


def load(cid):
    return json.loads((RULES / f"{cid}.json").read_text())


def _has_name(text, variants):
    plain = re.sub(r"#\w+", " ", text)          # a hashtag alone does not count as naming the streamer
    return any(re.search(r"(?<![\w#])" + re.escape(n) + r"(?!\w)", plain, re.I) for n in variants)


def _has_tag(caption, tag):
    return re.search(re.escape(tag) + r"(?!\w)", caption, re.I) is not None


def check_post(cid, caption, overlay_texts, platform, meta):
    r = load(cid); v = []
    texts = [caption, *overlay_texts]
    if r.get("name_required_in_caption_or_overlay") and not any(_has_name(t, r["name_variants"]) for t in texts):
        v.append(f"name: caption or overlay must name {r['streamer']}")
    for tag in r["required_hashtags"]:
        if not _has_tag(caption, tag):
            v.append(f"hashtag: caption must include {tag}")
    if platform not in r["platforms_we_use"]:
        v.append(f"platform: {platform} not in {r['platforms_we_use']}")
    if meta["duration"] > r["max_len_s"] + 0.05:
        v.append(f"length: {meta['duration']:.1f}s is too long (max {r['max_len_s']}s)")
    vods = r["footage"]["vods"]
    vid = str(meta.get("vod_id"))
    if vid not in vods:
        v.append(f"footage: VOD {vid} is not an approved {r['streamer']} source")
    elif meta["vod_start"] < vods[vid].get("min_offset_s", 0):
        v.append(f"footage: starts at {meta['vod_start']:.0f}s, before allowed offset {vods[vid]['min_offset_s']}s ({r['footage']['rule_text']})")
    if r.get("japanese_text_banned") and any(JAPANESE.search(t) for t in texts):
        v.append("language: Japanese text is banned for this campaign")
    if any(d in t for t in texts for d in DASHES):
        v.append("style: no em or en dashes in public text")
    return v


def _rows(ledger):
    ledger = pathlib.Path(ledger)
    if not ledger.exists():
        return []
    return list(csv.DictReader(ledger.open()))


def assign(clip_id, cid, vod_id, start, end, ledger=LEDGER, replaces=None):
    """replaces=<old clip id>: a re-packaged re-upload of the same moment after the old post was pulled.
    Allowed only for the same campaign and the same moment; recorded in state/replacements.csv."""
    ledger = pathlib.Path(ledger); ledger.parent.mkdir(parents=True, exist_ok=True)
    rows = _rows(ledger)
    if replaces and not any(r["clip_id"] == replaces and r["campaign"] == cid for r in rows):
        raise GuardError(f"{replaces} is not assigned to {cid}, nothing to replace")
    for row in rows:
        same_clip = row["clip_id"] == clip_id
        overlap = row["vod_id"] == str(vod_id) and float(row["start"]) < end and start < float(row["end"])
        if same_clip and row["campaign"] == cid:
            return "already assigned"
        if same_clip:
            raise GuardError(f"{clip_id} already belongs to campaign {row['campaign']}")
        if overlap and replaces and row["clip_id"] == replaces:
            continue
        if overlap and replaces and _replaced_by(row["clip_id"], ledger):
            continue   # an earlier version of the same moment, itself already replaced
        if overlap and row["campaign"] != cid:
            raise GuardError(f"moment overlaps {row['clip_id']} in campaign {row['campaign']}")
        if overlap:
            raise GuardError(f"moment overlaps {row['clip_id']} already assigned to {cid} (would be a repost)")
    new = not ledger.exists()
    with ledger.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["clip_id", "campaign", "vod_id", "start", "end"])
        w.writerow([clip_id, cid, vod_id, start, end])
    if replaces:
        rp = ledger.parent / "replacements.csv"; first = not rp.exists()
        with rp.open("a", newline="") as f:
            w = csv.writer(f)
            if first: w.writerow(["new_clip_id", "old_clip_id", "campaign", "recorded_at"])
            import datetime as _dt
            w.writerow([clip_id, replaces, cid, _dt.datetime.now().astimezone().isoformat(timespec="seconds")])
        return f"assigned (replaces {replaces})"
    return "assigned"


def _replaced_by(clip_id, ledger=LEDGER):
    rp = pathlib.Path(ledger).parent / "replacements.csv"
    return rp.exists() and any(r["old_clip_id"] == clip_id for r in csv.DictReader(rp.open()))


def _toks(s):
    return re.findall(r"[a-z0-9']+", s.lower())


STOP = set("the a an is are was to of and in on it this that i you he she we they my his her bro".split())


EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
TENSION = re.compile(r"\b(not ready|wasn'?t ready|no idea|didn'?t expect|never expected|can'?t believe|couldn'?t believe|wait (for|till|until)|"
                     r"face|reaction|the end|lost it|loses it|what happened|nobody|instantly|regret|reali[sz]ed|why|how)\b", re.I)
MAX_TENSION_WORDS = 8


def hook_words(hook):
    t = EMOJI.sub(" ", hook)
    return [w for w in re.findall(r"[^\s]+", t) if re.search(r"[A-Za-z0-9]", w)]


def is_plain_description(hook):
    """a hook that only describes the moment ("Sam fixing a sink in a game") creates no tension"""
    quoted = re.search(r'["\u201c][^"\u201d]+["\u201d]', hook)
    return not (quoted or "?" in hook or re.search(r"\bNOT\b", hook) or TENSION.search(hook))


def packaging_hook(hook, names):
    """tension or a third-person quote, <= 8 words, 1-2 emoji, streamer name in the first 3 words"""
    v = []
    words = hook_words(hook)
    if len(words) > MAX_TENSION_WORDS:
        v.append(f"hook: {len(words)} words (max {MAX_TENSION_WORDS})")
    n_emoji = len(EMOJI.findall(hook))
    if not 1 <= n_emoji <= 2:
        v.append(f"hook: {n_emoji} emoji (use 1 or 2)")
    first3 = " ".join(words[:3])
    if not any(re.search(r"(?<!\w)" + re.escape(nm) + r"(?!\w)", first3, re.I) for nm in names) and not any(
            re.search(r"(?<!\w)" + re.escape(nm) + r"'s(?!\w)", first3, re.I) for nm in names):
        v.append("hook: streamer name must be in the first 3 words")
    if is_plain_description(hook):
        v.append("hook: plain description; promise the reaction or outcome, or quote the streamer")
    return v


def score_hook(hook, names, transcript=""):
    """0-10 for hooks.md; 0 when a hard packaging rule fails"""
    v = packaging_hook(hook, names)
    if v: return 0, v
    s = 6
    words = hook_words(hook)
    s += 1 if len(words) <= 6 else 0
    s += 1 if re.search(r"\bNOT\b", hook) or "?" in hook else 0
    s += 1 if re.search(r'["\u201c]', hook) else 0            # the streamer's own words
    s += 1 if hook_words(hook)[0].strip("'s").lower() in [n.lower() for n in names] else 0
    return min(s, 10), []


def check_hook(hook, kind, source_line, transcript, names=None):
    """names given -> the packaging rules apply (tension/quote, <= 8 words, emoji, name first)"""
    v = []
    if names is not None:
        v += packaging_hook(hook, names)
        hook_txt = EMOJI.sub(" ", hook)
    else:
        hook_txt = hook
    if names is None and len(hook.split()) > MAX_HOOK_WORDS:
        v.append(f"hook: {len(hook.split())} words, keep it to about 10 (max {MAX_HOOK_WORDS})")
    if any(d in hook for d in DASHES):
        v.append("hook: no em or en dashes")
    src, tr = _toks(source_line), _toks(transcript)
    if not src:
        return v + ["hook: no source line"]
    sm = difflib.SequenceMatcher(None, src, tr, autojunk=False)
    longest = max((b.size for b in sm.get_matching_blocks()), default=0)
    matched = sum(b.size for b in sm.get_matching_blocks())
    if matched / len(src) < 0.85 or longest < min(3, len(src)):
        v.append("hook: source line not found in the transcript")
    for q in re.findall(r'["\u201c]([^"\u201d]+)["\u201d]', hook):   # text inside quotation marks must be word for word
        qt = _toks(q)
        if qt and " ".join(qt) not in " ".join(tr):
            v.append(f"hook: quoted text {q!r} is not verbatim in the transcript")
    if re.search(r"\b(first|only|never|last)\b", hook, re.I) and not re.search(r"\b(first|only|never|last)\b", " ".join(src)):
        v.append("hook: 'first/only/never/last' claim is not in the source line; verify it against the footage or drop it")
    if kind == "quote":
        content = [t for t in src if t not in STOP]
        ht = set(_toks(hook_txt))
        if content and sum(t in ht for t in content) / len(content) < 0.6:
            v.append("hook: quote hook does not use the transcript line's words")
    elif kind not in ("factual", "tension"):
        v.append("hook: kind must be quote, tension or factual")
    return v


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "check":
        cid, plat, cap, dur, vod, s, e, *ov = a[1:]
        out = check_post(cid, cap, ov, plat, {"duration": float(dur), "vod_id": vod, "vod_start": float(s), "vod_end": float(e)})
        print("OK" if not out else "\n".join(out)); sys.exit(1 if out else 0)
    elif a and a[0] == "assign":   # rules.py assign <clip_id> <campaign> <vod_id> <start> <end> [--replaces <old_clip_id>]
        rep = a[a.index("--replaces") + 1] if "--replaces" in a else None
        try: print(assign(a[1], a[2], a[3], float(a[4]), float(a[5]), replaces=rep))
        except GuardError as e: print("BLOCKED:", e); sys.exit(1)
    else:
        print(__doc__)
