from src.m4_healing_engine import features, rank, weighted_score
from src.m5_decision_review import decide


def el(**kw):
    base = {"tag": "button", "id": "", "name": "", "classes": [], "text": "", "xpath": "/html[1]/body[1]/form[1]/button[1]",
            "x": 100, "y": 200, "w": 90, "h": 34, "parent_tag": "div", "parent_id": "", "type": "submit", "placeholder": "", "truth": ""}
    base.update(kw)
    return base


def test_identical_elements_score_high():
    a = el(id="go", classes=["btn"], text="Go")
    assert weighted_score(features(a, a)) > 0.90   # empty attributes count as neutral (0.5)


def test_renamed_id_still_ranks_correct_element_first():
    stored = el(id="login-btn", classes=["btn", "btn-primary"], text="Log in")
    right = el(id="submit-action", classes=["btn", "btn-primary"], text="Log in", x=102, y=205)
    wrong = el(id="signup", classes=["outline"], text="Create account", x=300, y=400, w=140)
    ranked = rank(stored, [wrong, right], use_model=False)
    assert ranked[0]["candidate"] is right and ranked[0]["confidence"] > ranked[1]["confidence"]


def test_decision_thresholds():
    assert decide(0.90) == "auto-heal"
    assert decide(0.80) == "auto-heal"
    assert decide(0.79) == "review"
    assert decide(0.50) == "review"
    assert decide(0.49) == "fail"
