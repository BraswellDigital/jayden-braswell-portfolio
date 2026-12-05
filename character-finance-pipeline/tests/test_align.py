from align import align_words

def test_exact_match_keeps_times():
    script = ["You", "spend", "too", "much"]
    heard = [("you", 0.0, 0.2), ("spend", 0.2, 0.5), ("too", 0.5, 0.6), ("much.", 0.6, 0.9)]
    out = align_words(script, heard, total=1.0)
    assert [w for w, _, _ in out] == script
    assert out[1][1] == 0.2 and out[3][2] == 0.9

def test_misheard_word_gets_interpolated_time():
    script = ["Stop", "the", "DoorDash", "habit"]
    heard = [("stop", 0.0, 0.3), ("the", 0.3, 0.4), ("door", 0.4, 0.6), ("dash", 0.6, 0.8), ("habit", 0.8, 1.1)]
    out = align_words(script, heard, total=1.2)
    assert out[2][0] == "DoorDash"
    assert 0.35 <= out[2][1] <= 0.45 and 0.75 <= out[2][2] <= 0.85
    times = [t for _, s, e in out for t in (s, e)]
    assert times == sorted(times)

def test_no_whisper_words_spreads_evenly():
    out = align_words(["a", "b"], [], total=2.0)
    assert out[0][1] == 0.0 and out[1][2] == 2.0
