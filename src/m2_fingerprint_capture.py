"""M2 - Fingerprint Capture.

A fingerprint is a saved description of a web element: its tag, id, text, position and so on.
It is saved when a step passes, so that it can be used later if the element is no longer found.
Stored in D1 (a JSON file).
"""
import json
from pathlib import Path

from src.config import FINGERPRINT_FILE

# JavaScript that turns one page element into a plain dictionary (the fingerprint).
FP_JS = """
const fp = (el) => {
  const r = el.getBoundingClientRect();
  const cs = getComputedStyle(el);
  const path = (e) => {
    const parts = [];
    while (e && e.nodeType === 1) {
      let i = 1, s = e.previousElementSibling;
      while (s) { if (s.tagName === e.tagName) i++; s = s.previousElementSibling; }
      parts.unshift(e.tagName.toLowerCase() + '[' + i + ']');
      e = e.parentElement;
    }
    return '/' + parts.join('/');
  };
  const p = el.parentElement;
  const t = (el.innerText || '').trim() ||
            ((el.type === 'submit' || el.type === 'button') ? (el.value || '') : '');
  return {
    tag: el.tagName.toLowerCase(), id: el.id || '', name: el.getAttribute('name') || '',
    classes: Array.from(el.classList), text: t.slice(0, 60), xpath: path(el),
    x: Math.round(r.x + window.scrollX), y: Math.round(r.y + window.scrollY),
    w: Math.round(r.width), h: Math.round(r.height),
    parent_tag: p ? p.tagName.toLowerCase() : '', parent_id: p ? (p.id || '') : '',
    type: el.getAttribute('type') || '', placeholder: el.getAttribute('placeholder') || '',
    visible: r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none',
    truth: el.getAttribute('data-truth') || ''
  };
};
"""


def capture_element(page, selector):
    """Return the fingerprint of the first element that matches the selector."""
    return page.locator(selector).first.evaluate("(el) => {" + FP_JS + " return fp(el); }")


def list_candidates(page, tag):
    """Return fingerprints of all visible elements on the page with the given tag."""
    return page.evaluate(
        "(tag) => {" + FP_JS + " return Array.from(document.querySelectorAll(tag)).map(fp).filter(f => f.visible); }",
        tag,
    )


class FingerprintStore:
    """D1 - Fingerprint Repository (a small JSON file)."""

    def __init__(self, path: Path = FINGERPRINT_FILE):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {}

    def save_fingerprint(self, scope, name, fp):
        self.data[f"{scope}:{name}"] = fp
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2))

    def get(self, scope, name):
        return self.data.get(f"{scope}:{name}")

    def __len__(self):
        return len(self.data)
