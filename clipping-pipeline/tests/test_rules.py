import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import rules  # noqa: E402

GOOD = "Sample Streamer reacts to the plot twist #SampleStreamer"


def meta(**kw):
    m = {"duration": 28.0, "vod_id": "1002", "vod_start": 1000.0, "vod_end": 1028.0}
    m.update(kw)
    return m


def test_good_post_passes():
    assert rules.check_post("sample", GOOD, [], "tiktok", meta()) == []


def test_missing_hashtag():
    v = rules.check_post("sample", "Sample Streamer reacts", [], "tiktok", meta())
    assert any("#SampleStreamer" in x for x in v)


def test_hashtag_is_word_bounded():
    v = rules.check_post("sample", "Sample Streamer #SampleStreamerFans", [], "tiktok", meta())
    assert any("#SampleStreamer" in x for x in v)


def test_name_in_overlay_is_enough():
    assert rules.check_post("sample", "wild #SampleStreamer", ["Sample Streamer finds it"], "youtube", meta()) == []


def test_hashtag_alone_does_not_count_as_name():
    v = rules.check_post("sample", "wild #SampleStreamer", [], "tiktok", meta())
    assert any("name" in x for x in v)


def test_platform_not_used():
    v = rules.check_post("sample", GOOD, [], "x", meta())
    assert any("platform" in x for x in v)


def test_too_long():
    v = rules.check_post("sample", GOOD, [], "tiktok", meta(duration=41))
    assert any("long" in x for x in v)


def test_footage_offset_rule():
    bad = rules.check_post("sample", GOOD, [], "tiktok", meta(vod_id="1001", vod_start=100, vod_end=130))
    assert any("footage" in x for x in bad)
    ok = rules.check_post("sample", GOOD, [], "tiktok", meta(vod_id="1001", vod_start=900, vod_end=930))
    assert ok == []


def test_unknown_source_rejected():
    v = rules.check_post("sample", GOOD, [], "tiktok", meta(vod_id="999"))
    assert any("footage" in x for x in v)


def test_japanese_text_banned():
    v = rules.check_post("sample", "Sample Streamer すごい #SampleStreamer", [], "tiktok", meta())
    assert any("Japanese" in x for x in v)


def test_em_dash_banned():
    v = rules.check_post("sample", "Sample Streamer \u2014 wild #SampleStreamer", [], "tiktok", meta())
    assert any("dash" in x for x in v)


def test_guard_blocks_cross_campaign_duplicate(tmp_path):
    led = tmp_path / "assignments.csv"
    assert rules.assign("c1", "sample", "1002", 100, 130, ledger=led) == "assigned"
    assert rules.assign("c1", "sample", "1002", 100, 130, ledger=led) == "already assigned"
    with pytest.raises(rules.GuardError):
        rules.assign("c1", "other", "1002", 100, 130, ledger=led)
    with pytest.raises(rules.GuardError):
        rules.assign("c2", "other", "1002", 110, 140, ledger=led)


def test_guard_blocks_repost_in_same_campaign(tmp_path):
    led = tmp_path / "assignments.csv"
    rules.assign("c1", "sample", "1002", 100, 130, ledger=led)
    with pytest.raises(rules.GuardError):
        rules.assign("c2", "sample", "1002", 110, 140, ledger=led)


def test_hook_must_come_from_transcript():
    transcript = "i have been waiting a very long time for this"
    ok = rules.check_hook("waiting a very long time", "quote", "waiting a very long time", transcript)
    assert ok == []
    bad = rules.check_hook("I invented this line", "quote", "I invented this line", transcript)
    assert any("not found" in x for x in bad)


def test_quoted_text_must_be_verbatim():
    transcript = "this is so good"
    v = rules.check_hook('Sample says "this is really good"', "quote", "this is so good", transcript)
    assert any("verbatim" in x for x in v)
