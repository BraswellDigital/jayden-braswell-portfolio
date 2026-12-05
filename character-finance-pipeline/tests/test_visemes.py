from visemes import word_to_visemes, build_mouth_track

def test_bilabials_close_lips():
    assert word_to_visemes("map") == ["M", "A", "M"]

def test_vowel_groups():
    assert word_to_visemes("you") == ["O"]
    assert word_to_visemes("see") == ["E"]
    assert word_to_visemes("money") == ["M", "O", "E"]

def test_word_without_vowel_letters_still_moves():
    assert word_to_visemes("hmm") == ["M"]
    assert word_to_visemes("$500") != []

def test_silence_is_rest():
    track = build_mouth_track([("hello", 1.0, 1.5)], duration=3.0, fps=30)
    assert len(track) == 90
    assert all(s == "rest" for s in track[:28])
    assert all(s == "rest" for s in track[50:])
    assert any(s != "rest" for s in track[30:45])

def test_min_hold_no_single_frame_flicker():
    words = [("papa", 0.0, 0.2), ("mama", 0.2, 0.4), ("bob", 0.4, 0.5)]
    track = build_mouth_track(words, duration=1.0, fps=30)
    runs, cur, n = [], track[0], 0
    for s in track:
        if s == cur:
            n += 1
        else:
            runs.append(n); cur, n = s, 1
    runs.append(n)
    assert min(runs[:-1]) >= 2

def test_short_gap_does_not_snap_closed():
    words = [("open", 0.0, 0.5), ("arms", 0.53, 1.0)]
    track = build_mouth_track(words, duration=1.0, fps=30)
    assert "rest" not in track[14:17]
