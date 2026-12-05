from PIL import ImageFont
from config import SAFE, FONT_BOLD
import layout

def inside(box):
    x0, y0, x1, y1 = box
    return x0 >= SAFE[0] and y0 >= SAFE[1] and x1 <= SAFE[2] and y1 <= SAFE[3]

def test_caption_chunks_short():
    words = "this is a really long sentence about your emergency fund savings".split()
    chunks = layout.chunk_words(words, max_words=4, max_chars=20)
    assert all(len(c) <= 4 for c in chunks)
    assert sum(len(c) for c in chunks) == len(words)

def test_caption_box_inside_safe_zone():
    for text in ["hi", "EMERGENCY FUND", "Supercalifragilistic expialidocious savings"]:
        box, size = layout.fit_caption(text.split())
        assert inside(box), (text, box)

def test_hook_box_inside_safe_zone():
    for text in ["Emergency funds!", "The thief never touched your keys. He just waited for your clipboard."]:
        lines, size, box = layout.fit_hook(text)
        assert inside(box) and len(lines) <= 3

def test_hud_and_nfa_inside_safe_zone():
    assert inside(layout.hud_panel_box(n_bars=3))
    assert inside(layout.nfa_box())
    assert inside(layout.vote_box())

def test_nothing_overlaps_captions():
    cap = layout.CAPTION_BAND
    for b in (layout.hud_panel_box(3), layout.nfa_box(), layout.vote_box()):
        assert b[3] <= cap[1] or b[1] >= cap[3]

def _overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

def test_overlays_never_cover_face():
    for b in (layout.vote_box(), layout.nfa_box(), layout.CAPTION_BAND):
        assert not _overlap(b, layout.FACE_BOX), b

def test_mouth_above_caption_band():
    assert layout.FACE_BOX[3] <= layout.CAPTION_BAND[1]

def test_chunks_break_at_sentence_end():
    chunks = layout.chunk_words("keep an eye on your wallet. Not financial advice.".split())
    assert ["Not", "financial", "advice."] in chunks
