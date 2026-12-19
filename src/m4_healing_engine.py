"""M4 - AI Healing Engine.

Compares a stored fingerprint with every candidate element on the new page and gives each one a
confidence score between 0 and 1.

Two scores are combined:
  1. a weighted similarity score (easy to explain; idea from Nass et al., 2023), and
  2. the probability from a small scikit-learn model (random forest) trained on examples.
Confidence = average of the two. If no model file exists, only the weighted score is used.
"""
from difflib import SequenceMatcher
from pathlib import Path

from src.config import MODEL_FILE

FEATURE_NAMES = ["tag", "id", "name", "classes", "text", "xpath", "position", "size", "parent", "type", "placeholder"]
WEIGHTS = [0.12, 0.15, 0.10, 0.10, 0.15, 0.05, 0.10, 0.05, 0.05, 0.08, 0.05]  # sums to 1.0


def _text_sim(a, b):
    """0..1 similarity of two strings. Empty on both sides gives a neutral 0.5."""
    a, b = (a or "").lower(), (b or "").lower()
    if not a and not b:
        return 0.5
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def _jaccard(a, b):
    a, b = set(a or []), set(b or [])
    if not a and not b:
        return 0.5
    return len(a & b) / len(a | b)


def features(old, new):
    """Compare two fingerprints attribute by attribute. Returns 11 numbers between 0 and 1."""
    dist = ((old["x"] - new["x"]) ** 2 + (old["y"] - new["y"]) ** 2) ** 0.5
    size = 1 - min(1.0, (abs(old["w"] - new["w"]) + abs(old["h"] - new["h"])) / max(1, old["w"] + old["h"]))
    parent = 0.5 * (old["parent_tag"] == new["parent_tag"]) + 0.5 * _text_sim(old["parent_id"], new["parent_id"])
    return [
        1.0 if old["tag"] == new["tag"] else 0.0,
        _text_sim(old["id"], new["id"]),
        _text_sim(old["name"], new["name"]),
        _jaccard(old["classes"], new["classes"]),
        _text_sim(old["text"], new["text"]),
        _text_sim(old["xpath"], new["xpath"]),
        1 - min(1.0, dist / 600.0),
        size,
        parent,
        1.0 if old["type"] == new["type"] else 0.0,
        _text_sim(old["placeholder"], new["placeholder"]),
    ]


def weighted_score(feat):
    return sum(w * f for w, f in zip(WEIGHTS, feat))


_model_cache = {}


def load_model(path: Path = MODEL_FILE):
    if str(path) not in _model_cache:
        if Path(path).exists():
            import joblib
            _model_cache[str(path)] = joblib.load(path)
        else:
            _model_cache[str(path)] = None
    return _model_cache[str(path)]


def rank(stored, candidates, use_model=True):
    """Return candidates sorted from best to worst match, each with its scores.

    All candidates are scored with ONE call to the model (batch prediction). Calling the model
    once per candidate was about 5 ms each and made a 2,000-element page take about 11 seconds.
    """
    if not candidates:
        return []
    model = load_model() if use_model else None
    feats = [features(stored, cand) for cand in candidates]
    weighted = [weighted_score(f) for f in feats]
    ml = [None] * len(candidates) if model is None else [float(p) for p in model.predict_proba(feats)[:, 1]]
    ranked = []
    for cand, w, m in zip(candidates, weighted, ml):
        conf = w if m is None else (w + m) / 2
        ranked.append({"candidate": cand, "weighted": round(w, 3), "ml": None if m is None else round(m, 3),
                       "confidence": round(conf, 3)})
    ranked.sort(key=lambda r: r["confidence"], reverse=True)
    return ranked
