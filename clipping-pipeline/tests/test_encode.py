import sys, pathlib, subprocess, os, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import encode


@pytest.fixture(scope="module")
def noisy_master(tmp_path_factory):
    # hard-to-compress 1080x1920 noise with tone: worst case for the size target
    p = tmp_path_factory.mktemp("enc") / "master.mp4"
    # 10 fps source keeps the test file small on a tight disk; the encoder still outputs 30 fps
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "nullsrc=s=1080x1920:r=10,geq=random(1)*255:128:128",
                    "-f", "lavfi", "-i", "sine=f=440:r=48000", "-t", "34", "-c:v", "libx264", "-crf", "30", "-preset", "ultrafast",
                    "-c:a", "aac", "-shortest", str(p)], check=True)
    yield p
    p.unlink(missing_ok=True)


def test_bitrate_math():
    assert encode.video_kbps_for(35, 8) == int(8e6 * 8 * 0.97 / 35 / 1000 - 128)
    assert encode.video_kbps_for(35, 8) >= encode.MIN_VIDEO_KBPS


def test_encode_hits_target(noisy_master, tmp_path):
    out = tmp_path / "up.mp4"
    r = encode.encode(noisy_master, out, 8, 35)
    assert os.path.getsize(out) <= 8_000_000
    assert encode.verify(out) == []
    assert r["video_kbps"] >= encode.MIN_VIDEO_KBPS
    out.unlink()


def test_rejects_too_long(tmp_path):
    p = tmp_path / "long.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=1080x1920:r=30", "-f", "lavfi", "-i", "anullsrc",
                    "-t", "40", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(p)], check=True)
    with pytest.raises(ValueError):
        encode.encode(p, tmp_path / "o.mp4", 8, 35)


def test_verify_flags_wrong_size(tmp_path):
    p = tmp_path / "small.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=720x1280:r=30", "-f", "lavfi", "-i", "anullsrc",
                    "-t", "3", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(p)], check=True)
    assert any("1080x1920" in x for x in encode.verify(p))
