"""Regenerate sources.md from every scripts_in/*.json (one block per script, one line per claim)."""
import json
from config import ROOT

out = ["# sources.md", "", "Every on-screen or spoken finance claim, with its source. Regenerate with",
       "`.venv/bin/python scripts/build_sources.py` after adding scripts.", ""]
for p in sorted((ROOT / "scripts_in").glob("*.json")):
    s = json.loads(p.read_text())
    out.append(f"## {s['id']} ({s['topic']})")
    for src in s["sources"]:
        out.append(f"- {src['claim']}: {src['url']}" if isinstance(src, dict) else f"- {src}")
    out.append("")
(ROOT / "sources.md").write_text("\n".join(out))
print("wrote sources.md")
