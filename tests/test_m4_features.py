"""Unit tests for the scoring functions in M4 (white-box: boundary and special cases)."""
from src.m4_healing_engine import FEATURE_NAMES, WEIGHTS, features, rank, weighted_score
from tests.test_m4_m5_unit import el


def test_weights_add_up_to_one():
    assert abs(sum(WEIGHTS) - 1.0) < 1e-9 and len(WEIGHTS) == len(FEATURE_NAMES)


def test_every_feature_is_between_0_and_1():
    a = el(id="login-btn", classes=["btn"], text="Log in", x=10, y=10)
    b = el(tag="a", id="zzz", classes=["x", "y"], text="Different", x=900, y=1500, w=500, h=200, type="")
    for value in features(a, b):
        assert 0.0 <= value <= 1.0


def test_different_tag_scores_lower_than_same_tag():
    base = el(id="go", text="Go")
    same = el(id="go", text="Go")
    other = el(tag="a", id="go", text="Go", type="")
    assert weighted_score(features(base, same)) > weighted_score(features(base, other))


def test_both_empty_attribute_is_neutral_not_a_match():
    f = features(el(name=""), el(name=""))
    assert f[FEATURE_NAMES.index("name")] == 0.5


def test_unrelated_element_stays_below_auto_heal_threshold():
    login = el(id="login-btn", classes=["btn", "btn-primary"], text="Log in")
    signup = el(id="signup", classes=["outline"], text="Create account", x=300, y=420, w=140)
    assert weighted_score(features(login, signup)) < 0.80


def test_rank_with_no_candidates_returns_empty_list():
    assert rank(el(), [], use_model=False) == []


def test_confidence_with_model_stays_in_range():
    stored = el(id="login-btn", text="Log in")
    ranked = rank(stored, [el(id="a", text="Log in"), el(id="b", text="Cancel")], use_model=True)
    assert all(0.0 <= r["confidence"] <= 1.0 and r["ml"] is not None for r in ranked)
