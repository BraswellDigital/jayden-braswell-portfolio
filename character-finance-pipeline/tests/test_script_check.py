import copy
from script_check import check_script

GOOD = {
    "id": "t", "topic": "emergency fund", "hook_text": "Emergency funds!",
    "lines": [
        {"text": "You keep spending my... I mean YOUR money on takeout?", "emotion": "jealous", "keywords": ["YOUR"]},
        {"text": " ".join(["Save a little every single week into a separate account."] * 8), "emotion": "sweet", "keywords": ["save"]},
        {"text": "Follow so I can keep an eye on your wallet. Not financial advice.", "emotion": "smug", "keywords": []},
    ],
    "sources": ["https://www.consumerfinance.gov/"],
}

def test_good_script_passes():
    assert check_script(GOOD) == []

def test_word_count_bounds():
    s = copy.deepcopy(GOOD); s["lines"][1]["text"] = "Too short."
    assert any("word count" in e for e in check_script(s))

def test_nfa_required():
    s = copy.deepcopy(GOOD); s["lines"][2]["text"] = "Follow so I can keep an eye on your wallet."
    assert any("Not financial advice" in e for e in check_script(s))

def test_banned_claims():
    for bad in ["This is guaranteed to double your money.", "Buy TSLA now.", "Earn $5,000 a month passive income.",
                "Ape into this coin before it moons.", "It is risk-free."]:
        s = copy.deepcopy(GOOD); s["lines"][1]["text"] += " " + bad
        assert any("banned" in e for e in check_script(s)), bad

def test_warning_context_can_name_red_flags():
    s = copy.deepcopy(GOOD)
    s["lines"][1]["text"] += " Anyone promising guaranteed returns is a red flag."
    s["lines"][1]["context"] = "warning"
    assert check_script(s) == []

def test_resource_cta_needs_real_resource():
    s = copy.deepcopy(GOOD)
    s["lines"][2]["text"] = "Comment SAVE and I'll send you my budget sheet. Not financial advice."
    assert any("resource" in e for e in check_script(s))

def test_bad_emotion_and_missing_sources():
    s = copy.deepcopy(GOOD); s["lines"][0]["emotion"] = "horny"; s["sources"] = []
    errs = check_script(s)
    assert any("emotion" in e for e in errs) and any("source" in e for e in errs)

def test_keywords_must_appear_in_line():
    s = copy.deepcopy(GOOD); s["lines"][0]["keywords"] = ["bitcoin"]
    assert any("keyword" in e for e in check_script(s))
