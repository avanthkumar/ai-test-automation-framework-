"""Creates training examples for the matching model (data collection step of the design).

No real data is used. Starting from made-up element fingerprints, each one is changed in random
ways (new id, new classes, new text, moved, wrapped). A changed copy of the SAME element is a
positive example; a changed copy of a DIFFERENT element of the same tag is a negative example.
"""
import random

from src.m4_healing_engine import features

WORDS = ["user", "login", "submit", "pass", "email", "name", "search", "save", "next", "back", "cancel", "reset",
         "main", "action", "field", "input", "link", "primary", "outline", "form", "card", "box", "go", "send"]
TEXTS = ["Log in", "Sign in", "Submit", "Save", "Next", "Cancel", "Search", "Send", "Register", "Forgot password?",
         "Reset password", "Continue", "Back", "Create account", "Help", "Contact us"]


def _rand_el(rng):
    tag = rng.choice(["input", "button", "a"])
    name = rng.choice(WORDS)
    el = {"tag": tag, "id": f"{name}-{rng.choice(WORDS)}" if rng.random() < 0.8 else "", "name": name if tag == "input" else "",
          "classes": rng.sample(WORDS, rng.randint(1, 3)), "text": "" if tag == "input" else rng.choice(TEXTS),
          "x": rng.randint(20, 700), "y": rng.randint(20, 900), "w": rng.randint(60, 320), "h": rng.randint(20, 48),
          "parent_tag": rng.choice(["div", "form", "section"]), "parent_id": rng.choice(["", "main", "wrap", "box"]),
          "type": {"input": rng.choice(["text", "password", "email"]), "button": "submit", "a": ""}[tag],
          "placeholder": f"Enter {name}" if tag == "input" else ""}
    el["xpath"] = f"/html[1]/body[1]/div[{rng.randint(1,3)}]/{el['parent_tag']}[{rng.randint(1,2)}]/{tag}[{rng.randint(1,3)}]"
    return el


def _mutate(el, rng):
    m = dict(el, classes=list(el["classes"]))
    if rng.random() < 0.55: m["id"] = f"{rng.choice(WORDS)}-{rng.choice(WORDS)}" if rng.random() < 0.8 else ""
    if rng.random() < 0.30: m["name"] = rng.choice(WORDS) if m["name"] else ""
    if rng.random() < 0.55: m["classes"] = rng.sample(WORDS, rng.randint(1, 3))
    elif rng.random() < 0.3: m["classes"] = m["classes"][:1] + [rng.choice(WORDS)]
    if m["text"] and rng.random() < 0.45: m["text"] = rng.choice(TEXTS)
    if rng.random() < 0.40: m["xpath"] = m["xpath"].replace("div[", "section[1]/div[", 1)
    if rng.random() < 0.60: m["x"] += rng.randint(-120, 120); m["y"] += rng.randint(-60, 200)
    if rng.random() < 0.40: m["w"] = max(20, m["w"] + rng.randint(-30, 30)); m["h"] = max(16, m["h"] + rng.randint(-8, 8))
    if rng.random() < 0.30: m["parent_id"] = rng.choice(["", "auth", "inner"])
    if m["placeholder"] and rng.random() < 0.3: m["placeholder"] = "Enter " + rng.choice(WORDS)
    return m


def build_dataset(n_groups=700, seed=42):
    rng = random.Random(seed)
    X, y = [], []
    for _ in range(n_groups):
        pool = [_rand_el(rng) for _ in range(rng.randint(3, 6))]
        original = pool[0]
        X.append(features(original, _mutate(original, rng))); y.append(1)       # same element, changed
        same_tag = [e for e in pool[1:]] + [_rand_el(rng)]
        for other in same_tag:
            if other["tag"] == original["tag"]:
                X.append(features(original, _mutate(other, rng))); y.append(0)   # different element
    return X, y
