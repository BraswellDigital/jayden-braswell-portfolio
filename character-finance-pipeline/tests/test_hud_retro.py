from config import SAFE
import hud_retro as R
import layout as L

def inside(box, outer=SAFE):
    return box[0] >= outer[0] and box[1] >= outer[1] and box[2] <= outer[2] and box[3] <= outer[3]

def test_fit_returns_none_when_impossible():
    assert R.fit_size("X" * 200, R.PIXEL, max_w=100, sizes=(8, 7, 6)) is None

def test_fit_picks_largest_that_fits():
    s = R.fit_size("MISS DELPHINE", R.PIXEL, max_w=200, sizes=(16, 12, 8, 6))
    assert s is not None and R.text_w("MISS DELPHINE", R.PIXEL, s) <= 200

def test_name_tag_never_overflows_any_length():
    for name in ["MISS DELPHINE", "D", "MISS DELPHINE VANE OF THE FRENCH QUARTER BAYOU PARLOR"]:
        lay = R.name_tag_layout(name)
        if lay is not None:
            assert lay["text_box"][2] <= lay["panel"][2] - 2

def test_bar_labels_fit():
    for label in ["TRUST", "TEMPER", "SAVINGS", "CREDIT SCORE", "CHARM", "DEBT"]:
        lay = R.bar_label_layout(label)
        assert lay is None or lay["text_box"][2] <= lay["bar_x0"]

def test_dialog_text_fits_or_hides():
    for words in (["Bless", "your", "heart,", "sugar?"], ["Supercalifragilisticexpialidociousness" * 3]):
        lay = R.dialog_layout(words)
        if lay is not None:
            assert lay["text_box"][2] <= lay["box"][2] and lay["text_box"][0] >= lay["box"][0]

def test_panels_inside_safe_zone_and_off_face():
    for b in (R.hud_box(3), R.dialog_box(), R.nfa_box(), R.vote_box()):
        assert inside(b), b
        assert not (b[2] <= L.FACE_BOX[0] or L.FACE_BOX[2] <= b[0] or b[3] <= L.FACE_BOX[1] or L.FACE_BOX[3] <= b[1]) is False, b

def test_temper_flashes_at_max():
    assert R.temper_alert(1.0) and not R.temper_alert(0.6)

def test_side_badges_stay_in_safe_zone_and_off_face():
    box = R.hud_box(3)
    badge = (box[2] + 12, box[1], box[2] + 12 + R.text_w("+100", R.PIXEL, 24), box[3])
    assert badge[2] <= SAFE[2]
    assert badge[3] <= L.FACE_BOX[1] or badge[2] <= L.FACE_BOX[0]

def test_hook_fits_above_hud_or_hides():
    for text in ["Bless your heart", "A pyramid in a church hat is still a pyramid, sugar, every single time"]:
        lay = R.hook_layout(text)
        if lay:
            assert inside(lay["box"]) and lay["box"][3] <= R.hud_box(3)[1]
