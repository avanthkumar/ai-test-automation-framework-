"""M5 - Decision and Review.

Turns a confidence score into one of three decisions:
  auto-heal  (confidence >= 0.80)  use the new element and retry the step
  review     (0.50 to 0.79)        do not change anything; put the case in the review queue
  fail       (below 0.50)          let the test fail
Nothing is ever repaired silently: every decision is logged.
"""
import json

from src import db
from src.config import AUTO_HEAL_THRESHOLD, REVIEW_THRESHOLD, REVIEW_QUEUE_FILE


def decide(confidence, auto=AUTO_HEAL_THRESHOLD, review=REVIEW_THRESHOLD):
    if confidence >= auto:
        return "auto-heal"
    if confidence >= review:
        return "review"
    return "fail"


def add_to_review_queue(item, path=None):
    """Save a review item to the JSON file and, when no custom path is given, to the database too."""
    save_to_db = path is None
    path = path or REVIEW_QUEUE_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    queue = json.loads(path.read_text()) if path.exists() else []
    if item not in queue:
        queue.append(item)
    path.write_text(json.dumps(queue, indent=2))
    if save_to_db:
        db.add_review(item)
