# Clipping pipeline (core modules)

Video clip automation: decide what is allowed, pick a hook that is actually in the footage, and encode to a strict upload spec.

## The problem

Cutting short clips from long streams is repetitive, and the mistakes are expensive: using the same moment twice, writing a hook the speaker never said, or exporting a file that fails an upload check. I built tooling that makes those mistakes hard to make.

## What it does

This folder holds the self-contained core of a larger private pipeline:

- `scripts/rules.py`: per-campaign rule checks (required name and hashtag, allowed platforms, length limit, approved source and start offset, banned dashes and scripts), a ledger that stops one moment being assigned twice or to two campaigns, and hook validation that rejects any hook not found in the clip's own transcript. Quoted text must match word for word, and claims like "first" or "never" must be backed by the source line.
- `scripts/encode.py`: two-pass H.264 encode to 1080x1920 at 30 fps and 8 MB or less, with a bitrate floor, a retry loop, and a `verify()` health check that fully decodes the output to catch truncated files.

The rest of the private pipeline (finding candidate moments, face-cam detection, scoring, rendering overlays, metrics) is not included. It depends on specific channels and campaigns, so I replaced them with a made-up sample.

## How it works

```mermaid
flowchart LR
    A[candidate moment + transcript] --> B[rules.check_hook: hook must come from transcript]
    B --> C[rules.assign: one moment, one campaign]
    C --> D[render master]
    D --> E[encode.py: two-pass to 8 MB]
    E --> F[encode.verify: size, spec, full decode]
    F --> G[rules.check_post: caption, platform, length, source]
```

## Stack

Python 3, ffmpeg, ffprobe, pytest.

## Run it with sample data

`rules/sample.json` is a made-up campaign ("Sample Streamer"). No real channels or campaigns are included.

```bash
pip install -r requirements.txt
python -m pytest -q tests
python scripts/rules.py check sample tiktok "Sample Streamer reacts #SampleStreamer" 28 1002 1000 1028
```

The encoder tests need ffmpeg and ffprobe on your PATH and take about 40 seconds because they encode a worst-case noise clip.

## Results I can verify

Measured on 5 December 2026:

- 19 tests pass on the code in this folder (15 rule, ledger and hook tests, 4 encoder tests). The full log is in [results/pytest_2026-12-05.txt](results/pytest_2026-12-05.txt).
- In the full private pipeline, 48 tests pass (about 2,350 lines of Python including tests), and 13 upload files made by it are all 1080x1920 at 30 fps and between 7.6 and 7.9 MB. I verified those on my machine; the private code is not in this repo.
- The 15 rule tests here were rewritten for the sample campaign. They exercise the same logic as the private tests.

## What's next

- Move the sample rules to a documented schema file.
- Add a transcript-to-hook demo that runs end to end on a public-domain clip.
- Port the face-cam detector and its tests with synthetic frames in place of saved ones.
