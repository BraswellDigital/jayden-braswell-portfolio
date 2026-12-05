"""Two-pass H.264/AAC encode to a hard byte budget."""
import os
import subprocess
from pathlib import Path

from config import AUDIO_KBPS, MAX_SECONDS


def video_bitrate_kbps(duration, target_bytes, audio_kbps=AUDIO_KBPS, headroom=0.95):
    if duration > 60 or duration > MAX_SECONDS + 1:
        raise ValueError(f"duration {duration:.1f}s exceeds the 60s limit")
    total_kbps = target_bytes * 8 * headroom / duration / 1000
    kb = int(total_kbps - audio_kbps)
    if kb < 200:
        raise ValueError("budget too small")
    return kb


def _duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def two_pass_encode(src, dst, target_bytes, workdir, audio_kbps=AUDIO_KBPS):
    src, dst, workdir = Path(src), Path(dst), Path(workdir)
    dur = _duration(src)
    factor = 1.0
    for _ in range(4):
        kb = int(video_bitrate_kbps(dur, target_bytes, audio_kbps) * factor)
        log = str(workdir / "x264pass")
        common = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-c:v", "libx264", "-preset", "slow",
                  "-b:v", f"{kb}k", "-maxrate", f"{int(kb*1.6)}k", "-bufsize", f"{kb*2}k",
                  "-pix_fmt", "yuv420p", "-profile:v", "high", "-passlogfile", log]
        subprocess.run(common + ["-pass", "1", "-an", "-f", "mp4", os.devnull], check=True)
        subprocess.run(common + ["-pass", "2", "-c:a", "aac", "-b:a", f"{audio_kbps}k", "-ar", "48000",
                                 "-movflags", "+faststart", str(dst)], check=True)
        if dst.stat().st_size <= target_bytes:
            return dst
        factor *= 0.88
    raise RuntimeError(f"could not hit {target_bytes} bytes")
