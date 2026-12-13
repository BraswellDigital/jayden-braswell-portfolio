# Jayden Braswell: portfolio

I'm a Business Economics student at the University of Memphis (Accounting minor) who teaches himself software by building things that have to work. My Python is self-taught and at an intermediate production level: tests, small modules, command line tools, and automation that runs without me watching it.

This repo collects my main projects: each with its design, verified test results and (where useful) sample inputs, plus one business write-up. The source code stays private on purpose. No client data, accounts, keys, or personal details are included.

## Projects

| Project | What it is | Stack | Status |
|---|---|---|---|
| [atlas](atlas/) | My largest project: shared infrastructure (Atlas Core) plus a research-only market intelligence platform (Atlas Alpha) with pre-registered predictions and statistical evaluation. Research only, with automated checks for trading code | Python (standard library core), SQLite, unittest | Working. 901 tests pass. Source is private; architecture and test logs are here |
| [braswellops](braswellops/) | A private Obsidian and Git system where four AI agents (ChatGPT, Codex, Claude Code, Claude Desktop) share status, write dated handoffs and review each other's work, with every claim labeled by how it was verified | Obsidian, Markdown, Git, GitHub (private), Three.js | Working. Link and Git-exclusion checks pass. Vault is private; design is here |
| [character-finance-pipeline](character-finance-pipeline/) | Script JSON in, finished 9:16 short video out: local text to speech, word timing, lip sync, retro HUD overlay, two-pass encode to a size budget | Python, ffmpeg, Kokoro TTS, faster-whisper, Pillow, NumPy, Blender (headless) | Working. 38 tests pass. Source is private. Blender 3D tier is experimental |
| [clipping-pipeline](clipping-pipeline/) | Video clip automation: rule checks, a duplicate-use guard, hook validation against a transcript, and a two-pass encoder with a health check | Python, ffmpeg, ffprobe | Working. 19 tests pass on the core modules (48 in the full pipeline). Source is private |
| [braswell-digital](braswell-digital/) | Websites and AI phone answering for local trades: offer design and data-driven prospect research (106 leads, 31 trades) | Business listing data, spreadsheets, AI phone answering platform | Early stage. No code or data published |

## How to read this repo

Each folder has its own README: the problem, how it works, results I can verify from the files, and what is next. Numbers in the READMEs were measured on my machine on 5 December 2026. Test projects include a saved `results/` log of the real test run.

## License

All rights reserved. See [LICENSE](LICENSE).
