"""M1 - Test Execution.

SelfHealingPage wraps a Playwright page. Test steps (click, fill) go through it:

  record   mode: find element normally and save its fingerprint (M2).
  baseline mode: find element normally; if it is missing the step fails (traditional automation).
  heal     mode: if the element is missing, M3 reports it, M4 scores candidates, M5 decides.
"""
from src import m2_fingerprint_capture as m2
from src import m3_failure_detection as m3
from src import m4_healing_engine as m4
from src import m5_decision_review as m5


class StepFailed(AssertionError):
    """A test step could not be completed."""


class SelfHealingPage:
    def __init__(self, page, mode="heal", store=None, scope="login", use_model=True):
        assert mode in ("record", "baseline", "heal")
        self.page, self.mode, self.scope, self.use_model = page, mode, scope, use_model
        self.store = store if store is not None else m2.FingerprintStore()
        self.events = []  # every step is recorded here (goes to D2 and the report)

    # ---- finding an element -------------------------------------------------
    def _find(self, name, selector, action):
        event = {"step": name, "action": action, "locator": selector, "status": "passed",
                 "new_locator": None, "confidence": None, "decision": None, "correct": None}
        try:
            loc = m3.locate(self.page, name, selector)
            if self.mode == "record":
                self.store.save_fingerprint(self.scope, name, m2.capture_element(self.page, selector))
            self.events.append(event)
            return loc
        except m3.LocatorFailure as failure:
            if self.mode != "heal":
                event["status"] = "failed"
                self.events.append(event)
                raise StepFailed(str(failure))
            return self._heal(name, selector, event, failure)

    def _heal(self, name, selector, event, failure):
        stored = self.store.get(self.scope, name)
        if stored is None:
            event["status"] = "failed"
            self.events.append(event)
            raise StepFailed(f"{failure} (no saved fingerprint to compare with)")
        candidates = m2.list_candidates(self.page, stored["tag"])
        ranked = m4.rank(stored, candidates, use_model=self.use_model)
        if not ranked:
            event.update(status="failed", decision="fail", confidence=0.0)
            self.events.append(event)
            raise StepFailed(f"{failure}; no candidate elements on the page")
        best = ranked[0]
        decision = m5.decide(best["confidence"])
        event.update(confidence=best["confidence"], decision=decision,
                     new_locator="xpath=" + best["candidate"]["xpath"],
                     correct=(best["candidate"]["truth"] == name) if best["candidate"]["truth"] else None)
        if decision == "auto-heal":
            event["status"] = "healed"
            self.events.append(event)
            return self.page.locator(event["new_locator"]).first
        event["status"] = "needs-review" if decision == "review" else "failed"
        self.events.append(event)
        if decision == "review":
            m5.add_to_review_queue({"step": name, "old_locator": selector, "suggested": event["new_locator"],
                                    "confidence": best["confidence"]})
        raise StepFailed(f"{failure}; best match confidence {best['confidence']} -> {decision}")

    # ---- test steps ---------------------------------------------------------
    def click(self, name, selector):
        self._find(name, selector, "click").click()

    def fill(self, name, selector, value):
        self._find(name, selector, "fill").fill(value)

    def text_of(self, selector):
        return self.page.inner_text(selector)
