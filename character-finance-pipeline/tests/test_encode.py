import subprocess, shutil
import pytest
from encode import video_bitrate_kbps, two_pass_encode

def test_bitrate_budget_math():
    kb = video_bitrate_kbps(duration=45.0, target_bytes=8_000_000, audio_kbps=96)
    total_bits = (kb + 96) * 1000 * 45.0
    assert total_bits <= 8_000_000 * 8 * 0.95
    assert kb > 900

def test_longer_video_lower_bitrate():
    assert video_bitrate_kbps(59, 8_000_000, 96) < video_bitrate_kbps(30, 8_000_000, 96)

def test_rejects_over_60s():
    with pytest.raises(ValueError):
        video_bitrate_kbps(61, 8_000_000, 96)

@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg missing")
def test_two_pass_hits_size(tmp_path):
    src = tmp_path / "src.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=6",
                    "-f", "lavfi", "-i", "sine=f=440:d=6", "-c:v", "libx264", "-crf", "10",
                    "-c:a", "aac", "-shortest", str(src)], check=True)
    out = tmp_path / "out.mp4"
    two_pass_encode(src, out, target_bytes=600_000, workdir=tmp_path)
    assert out.stat().st_size <= 600_000
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name",
                            "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout
    assert "h264" in probe and "aac" in probe
