# Jayden Braswell: portfolio

I'm a Business Economics student at the University of Memphis (Accounting minor) who teaches himself software by building things that have to work. My Python is self-taught and at an intermediate production level: tests, small modules, command line tools, and automation that runs without me watching it.

This repo collects three projects and one business case study from my own machine, cleaned for public viewing. Everything here runs on sample or generated data. No client data, accounts, keys, or personal details are included.

## Projects

| Project | What it is | Stack | Status |
|---|---|---|---|
| [character-finance-pipeline](character-finance-pipeline/) | Script JSON in, finished 9:16 short video out: local text to speech, word timing, lip sync, retro HUD overlay, two-pass encode to a size budget | Python, ffmpeg, Kokoro TTS, faster-whisper, Pillow, NumPy, Blender (headless) | Working. 38 tests pass. Blender 3D tier is written but experimental |
| [clipping-pipeline](clipping-pipeline/) | Video clip automation: rule checks, a duplicate-use guard, hook validation against a transcript, and a two-pass encoder with a health check | Python, ffmpeg, ffprobe | Core modules included and tested (19 tests). Full pipeline stays private |
| [jobpilot](jobpilot/) | Application tracker and answer library with paced automation and human approval | CSV, Markdown, browser automation under written rules | In daily use. Workflow and schema, not a code library |
| [braswell-digital](braswell-digital/) | Case study: how I diagnosed a zero-conversion cold-calling campaign as a sampling bias, rebuilt the prospect list, and designed an offer around a vendor's no-resale terms | Business listing data, spreadsheets, AI phone answering platform | Early stage. No code or data published |

## How to read this repo

Each folder has its own README: the problem, how it works, how to run it with sample data, results I can verify from the files, and what is next. Numbers in the READMEs were measured on my machine on 5 December 2026. Test projects include a saved `results/` log of the real test run.

## License

MIT. See [LICENSE](LICENSE).
