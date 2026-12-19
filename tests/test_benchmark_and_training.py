"""Tests for the performance requirement (NFR: scoring 2,000 candidates in under 2 seconds) and the model trainer."""
import time

from src import benchmark, train_model
from src.m4_healing_engine import rank


def test_wide_page_has_requested_number_of_buttons():
    assert benchmark.wide_page_html(25).count("<button") == 25


def test_benchmark_scoring_returns_one_row_per_size():
    rows = benchmark.bench_scoring(sizes=[10, 50], reps=1)
    assert [r["elements"] for r in rows] == [10, 50] and all(r["with_model_s"] >= 0 for r in rows)


def test_scoring_2000_candidates_meets_latency_requirement():
    import random
    from src.training_data import _rand_el
    rng = random.Random(1)
    cands = []
    for _ in range(2000):
        el = _rand_el(rng); el["tag"] = "button"; cands.append(el)
    start = time.perf_counter()
    ranked = rank(cands[0], cands)
    elapsed = time.perf_counter() - start
    assert len(ranked) == 2000 and elapsed < 2.0, f"scoring took {elapsed:.2f}s"


def test_train_model_saves_a_model_file(tmp_path, monkeypatch):
    monkeypatch.setattr(train_model, "MODEL_FILE", tmp_path / "m.joblib")
    monkeypatch.setattr(train_model, "DATA_DIR", tmp_path)
    monkeypatch.setattr(train_model, "build_dataset", lambda: __import__("src.training_data", fromlist=["x"]).build_dataset(n_groups=120))
    train_model.main()
    assert (tmp_path / "m.joblib").exists()
