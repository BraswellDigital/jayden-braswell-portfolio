"""Topic in, checked script JSON out.

Uses the local `claude` CLI (an existing Claude Code login, no extra API key)
to draft, then runs script_check and retries with the errors until it passes.

    .venv/bin/python scripts/script_writer.py "how a high-yield savings account works" --persona vesper
    .venv/bin/python scripts/script_writer.py "gift card scams" --persona rook --vote

Every drafted script is marked "reviewed": false. A human (or the reviewer pass) must
check each claim against its sources and flip it to true before posting.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from config import ROOT
from script_check import check_script

EXAMPLE = json.loads((ROOT / "scripts_in" / "01_emergency_fund.json").read_text())

PROMPT = """You write 30 to 45 second scripts for an ORIGINAL animated finance character.
Persona: {name}, {archetype}: {tagline}. Comedy engine: she is possessive about the viewer's MONEY
(jealous of lenders, protective of savings). Flirty-teasing is fine, strictly PG-13: no sexual content.
She is an adult professional; never reference school or youth.

Topic: {topic}

Rules (a validator will reject the script otherwise):
- 90 to 120 spoken words in total across all lines. 5 to 7 lines.
- Line 1 is the hook: {hook_rule}
- One clear, ACCURATE, general-education tip in 2 or 3 beats, then a payoff, then a call to action.
- CTA: "Follow so I can keep an eye on your wallet." or similar. Do NOT offer to send any resource.
- The last line must end with "Not financial advice."
- No specific stock/crypto/ticker calls, no income claims, no "guaranteed", "risk-free", "passive income",
  "money method". If you must name a red flag a scammer uses, set "context": "warning" on that line.
- emotion per line: one of neutral, smug, jealous, sweet, angry.
- keywords: 1 to 3 words that literally appear in that line (shown highlighted).
- Optional "sfx": pop, ding, whoosh, thud, sparkle, heartbeat, cash. Optional "say" if TTS needs a respelling.
- hud_bars: 2 of AFFECTION, SAVINGS, DEBT, CREDIT SCORE, SECURITY, TRUST; "hud" per line moves them (0..1).
- sources: 2 or 3 objects {{"claim","url"}} from CFPB, FTC, IRS, FDIC, SEC/Investor.gov, myFICO, Investopedia.
- caption: in character, one emoji max per sentence, a question that invites comments.
- hashtags: 4 topic tags. No em dashes anywhere.
{vote_rule}
Return ONLY the JSON object, same shape as this example:
{example}
"""


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:40]


def draft(topic, persona_key, vote=False, story_hook=False, tries=3):
    if not shutil.which("claude"):
        sys.exit("The `claude` CLI is not on PATH. Write the JSON by hand using scripts_in/01_emergency_fund.json as a template.")
    personas = json.loads((ROOT / "personas.json").read_text())
    p = personas[persona_key]
    prompt = PROMPT.format(
        name=p["name"], archetype=p["archetype"], tagline=p["tagline"], topic=topic,
        hook_rule=("a one-line mini story (e.g. 'He paid a $3 toll he never owed.'), then the lesson."
                   if story_hook else "a teasing, possessive line about the viewer's money habit."),
        vote_rule=('- Add "vote": {"line": <index of the line that asks>, "prompt": "...", '
                   '"a": {"label": "...", "color": "black"}, "b": {"label": "...", "color": "blue"}} and have that '
                   'line ask viewers to comment a black heart or a blue heart.' if vote else ""),
        example=json.dumps(EXAMPLE, ensure_ascii=False))
    errs = []
    for attempt in range(tries):
        msg = prompt + (f"\nYour previous attempt failed these checks, fix them: {errs}" if errs else "")
        r = subprocess.run(["claude", "-p", msg], capture_output=True, text=True, timeout=300)
        out = r.stdout + r.stderr
        if "Not logged in" in out:
            sys.exit("The claude CLI is not logged in. Open Terminal, run `claude`, and log in once; then rerun this.")
        m = re.search(r"\{.*\}", out, re.S)
        if not m:
            errs = ["no JSON object returned"]
            continue
        try:
            s = json.loads(m.group(0))
        except json.JSONDecodeError as e:
            errs = [f"invalid JSON: {e}"]
            continue
        s.update({"id": s.get("id") or slug(topic), "persona": persona_key, "reviewed": False,
                  "background": p.get("background", "office")})
        errs = check_script(s)
        if not errs:
            return s
    sys.exit(f"could not produce a passing script: {errs}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("topic")
    ap.add_argument("--persona", default="vesper")
    ap.add_argument("--vote", action="store_true")
    ap.add_argument("--story-hook", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    s = draft(a.topic, a.persona, a.vote, a.story_hook)
    path = Path(a.out) if a.out else ROOT / "scripts_in" / f"{s['id']}.json"
    if path.exists():
        sys.exit(f"{path} exists; pass --out to choose another name")
    path.write_text(json.dumps(s, indent=2, ensure_ascii=False))
    print("wrote", path, "(reviewed: false; verify sources before rendering)")
