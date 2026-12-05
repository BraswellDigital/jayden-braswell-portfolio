#!/usr/bin/env python3
"""Two-pass H.264 encode to a target file size (v4 upload spec).
usage: encode.py <master.mp4> <out.mp4> [--max-mb 8] [--max-s 35]
Spec: 1080x1920, 30 fps, yuv420p, AAC 128k 48 kHz, faststart, size <= max-mb (1 MB = 1,000,000 bytes),
duration <= max-s. Retries at a lower bitrate if the first result is over target. Never drops below
MIN_VIDEO_KBPS; if the clip cannot fit at that rate it fails instead (shorten the clip)."""
import json, os, pathlib, subprocess, sys, tempfile

AUDIO_KBPS = 128
MIN_VIDEO_KBPS = 1400
MUX_OVERHEAD = 0.97          # leave ~3% for container overhead


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,width,height,r_frame_rate,codec_name",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def video_kbps_for(duration, max_mb):
    total_kbps = max_mb * 1_000_000 * 8 * MUX_OVERHEAD / duration / 1000
    return int(total_kbps - AUDIO_KBPS)


def encode(src, out, max_mb=8.0, max_s=35.0):
    info = probe(src); dur = float(info["format"]["duration"])
    if dur > max_s + 0.05:
        raise ValueError(f"{src}: {dur:.1f}s is over the {max_s}s cap")
    vk = video_kbps_for(dur, max_mb)
    if vk < MIN_VIDEO_KBPS:
        raise ValueError(f"{src}: needs {vk} kbps to fit {max_mb} MB, below the {MIN_VIDEO_KBPS} kbps floor; shorten it")
    with tempfile.TemporaryDirectory(prefix="v4enc_") as td:
        log = os.path.join(td, "pass")
        for attempt in range(3):
            common = ["-vf", "scale=1080:1920:flags=lanczos,fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "slow",
                      "-b:v", f"{vk}k", "-maxrate", f"{int(vk*1.5)}k", "-bufsize", f"{vk*2}k", "-profile:v", "high",
                      "-passlogfile", log]
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), *common, "-pass", "1", "-an", "-f", "mp4", os.devnull], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), *common, "-pass", "2",
                            "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k", "-ar", "48000", "-movflags", "+faststart", str(out)], check=True)
            size = os.path.getsize(out)
            if size <= max_mb * 1_000_000:
                return {"out": str(out), "bytes": size, "video_kbps": vk, "duration": dur, "attempts": attempt + 1}
            vk = int(vk * max_mb * 1_000_000 / size * 0.97)
            if vk < MIN_VIDEO_KBPS:
                break
    raise RuntimeError(f"{src}: could not reach {max_mb} MB above the bitrate floor")


def verify(path, max_mb=8.0, max_s=35.0):
    """Upload health check: returns a list of problems ([] = ready)."""
    p = []
    if not pathlib.Path(path).exists():
        return ["missing file"]
    try:
        info = probe(path)
    except subprocess.CalledProcessError:
        return ["ffprobe failed (corrupt file)"]
    size = int(info["format"]["size"]); dur = float(info["format"]["duration"])
    v = [s for s in info["streams"] if s["codec_type"] == "video"]
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    if size > max_mb * 1_000_000: p.append(f"size {size/1e6:.2f} MB over {max_mb} MB")
    if dur > max_s + 0.05: p.append(f"duration {dur:.1f}s over {max_s}s")
    if not v or (v[0]["width"], v[0]["height"]) != (1080, 1920): p.append("video is not 1080x1920")
    if v and v[0]["r_frame_rate"] not in ("30/1", "30000/1000"): p.append(f"frame rate {v[0]['r_frame_rate']} is not 30")
    if v and v[0]["codec_name"] != "h264": p.append("video codec is not h264")
    if not a: p.append("no audio track")
    # full decode to catch truncated files
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"], capture_output=True, text=True)
    if r.returncode or r.stderr.strip(): p.append("decode errors: " + r.stderr.strip()[:200])
    return p


if __name__ == "__main__":
    args = sys.argv[1:]
    mb = float(args[args.index("--max-mb") + 1]) if "--max-mb" in args else 8.0
    ms = float(args[args.index("--max-s") + 1]) if "--max-s" in args else 35.0
    r = encode(args[0], args[1], mb, ms); print(json.dumps(r)); probs = verify(args[1], mb, ms)
    print("verify:", "OK" if not probs else probs); sys.exit(1 if probs else 0)
