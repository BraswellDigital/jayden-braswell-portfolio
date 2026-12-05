# Character finance pipeline

Script JSON in, finished vertical video out. Runs locally with no monthly cost.

## The problem

Short educational videos about personal finance take hours to make by hand: write, record, edit, caption, encode. I wanted a repeatable pipeline where the only creative input is a short script file, and where every video is checked for rules (word count, a not-financial-advice line, no stock-picking language) before it is rendered.

## What it does

- Checks a script file: word count, required disclaimer, banned claims, honest calls to action.
- Generates narration with local text to speech (Kokoro).
- Gets word timestamps (faster-whisper) and aligns them back to the exact script words.
- Turns words into five mouth shapes for lip sync, with a minimum hold time.
- Draws a retro game-style HUD (stat bars that change as the story moves), hook line, keyword-highlight captions, a vote card and an end card, all inside the phone-safe zone.
- Mixes voice, ducked music and sound effects, all synthesized from code.
- Encodes with two-pass x264 to a byte budget and retries lower if the file comes out over.
- Optional 3D tier: a headless Blender render of a VRM character. Written, but experimental and not part of the verified results below.

## How it works

```mermaid
flowchart LR
    A[script.json] --> B[script_check.py]
    B --> C[tts.py: Kokoro]
    C --> D[timing.py + align.py: word times]
    D --> E[visemes.py: mouth shapes]
    E --> F[render.py: rig, scene, HUD, captions]
    G[gen_audio_assets.py: music + SFX] --> F
    F --> H[encode.py: two-pass x264]
    H --> I[mp4 + QC sheet + caption.md]
```

## Stack

Python, ffmpeg, Kokoro TTS, faster-whisper, Pillow, NumPy, soundfile, Blender (headless, optional), pytest.

## Run it with sample data

Two sample scripts are in `sample_data/`.

Run the tests (verified):

```bash
pip install -r requirements.txt
python -m pytest -q tests
```

Check a sample script:

```bash
python scripts/script_check.py sample_data/01_emergency_fund.json
```

A full render also needs Kokoro and faster-whisper installed and the generated assets (backgrounds, character rigs, music). Those come from `scripts/make_backgrounds.py`, `scripts/make_placeholder_rig.py`, `scripts/make_delphine_rig.py` and `scripts/gen_audio_assets.py`. I have not re-run a full render from a fresh checkout of this repo, so treat that path as unverified. Copy `.env.example` to `.env` only if you want the optional ElevenLabs backend.

## Results I can verify

Measured on 5 December 2026:

- 38 tests pass (`python -m pytest -q tests`, 4 seconds). The full log is in [results/pytest_2026-12-05.txt](results/pytest_2026-12-05.txt).
- About 2,900 lines of Python across 29 files in this folder, including tests.
- 10 finished videos rendered from 10 script files. All are 1080x1920 at 30 fps, under 8 MB (largest 7.82 MB) and under 60 seconds (longest 57.5 s).
- Every character, background, sound effect and music track is generated from code in this repo, so there are no third-party asset licenses to track beyond the fonts and the TTS model.

## Screenshots

QC sheets from real runs (three frames per video, taken by the pipeline itself):

![QC sheet, first character](screenshots/qc_sheet_first_run.jpg)
![QC sheet, second character with retro HUD](screenshots/qc_sheet_tier_a_run.jpg)

## What's next

- Run and verify the Blender tier end to end.
- Add a one-command setup that builds all generated assets.
- Add a regression test that renders a short sample and checks the encoded file.
