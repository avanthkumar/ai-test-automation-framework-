import pytest

from src import m5_decision_review
from src.m1_test_execution import StepFailed
from src.m2_fingerprint_capture import FingerprintStore
from src.m7_evaluation import record_original, run_one

# variant -> (traditional test passes?, framework test passes?)
EXPECTED = {
    "v2_ids_renamed": (False, True),
    "v3_classes_changed": (False, True),
    "v4_text_changed": (False, True),
    "v5_layout_moved": (True, True),       # nothing breaks: framework must not interfere
    "v6_wrapped": (False, True),
    "v8_button_removed": (False, False),   # element is really gone: must fail, not be "healed"
}


@pytest.fixture
def learned(browser, store):
    assert record_original(browser, store)["passed"]
    return store


@pytest.mark.parametrize("variant,expected", EXPECTED.items())
def test_variants(browser, learned, variant, expected):
    base = run_one(browser, variant, "baseline", learned)
    heal = run_one(browser, variant, "heal", learned)
    assert (base["passed"], heal["passed"]) == expected
    assert not [e for e in heal["events"] if e["correct"] is False and e["status"] == "healed"], "wrong repair"


def test_low_confidence_goes_to_review_queue(browser, learned, tmp_path):
    heal = run_one(browser, "v7_combined", "heal", learned)
    assert not heal["passed"]
    assert any(e["status"] == "needs-review" for e in heal["events"])
    assert (tmp_path / "review_queue.json").exists()


def test_no_saved_fingerprint_means_no_healing(browser, tmp_path):
    empty = FingerprintStore(tmp_path / "empty.json")
    heal = run_one(browser, "v2_ids_renamed", "heal", empty)
    assert not heal["passed"] and "no saved fingerprint" in heal["error"]
