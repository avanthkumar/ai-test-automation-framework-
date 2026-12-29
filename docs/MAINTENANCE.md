# Maintenance Plan (summary)

Version: see `src/__init__.py` (shown by `/api/health`). History: `CHANGELOG.md`.

## Types of maintenance
| Type | Meaning | In this project |
|---|---|---|
| Corrective | Fix faults found after release | Bug fixes such as the HTTP 500 on bad input |
| Adaptive | Adjust to a changed environment | New Python, Playwright, or Chromium versions; new page styles |
| Perfective | Improve or extend features | Retrain the model with approved/rejected review decisions |
| Preventive | Avoid future problems | Dependabot updates, regression tests, database backup and pruning |

## Schedule
| When | What |
|---|---|
| Every week | Check the CI result; review Dependabot pull requests; clear the review queue |
| Every month | `python -m src.maintenance backup`, `check`, `prune --days 90`; run `python -m src.benchmark`; read heal and false-heal rates |
| Every quarter | Update Python, Playwright, Chromium; retrain the model; review known limitations; test on the new versions |
| Every release | Run all tests; update `CHANGELOG.md`; tag and publish a GitHub release |

## Requests and fixes
1. Open a GitHub issue with the bug or enhancement template.
2. Label it (bug, enhancement) and set a priority.
3. Work on a `fix/...` or `feature/...` branch; open a pull request; the CI tests must pass.
4. Use version numbers: PATCH for fixes (0.5.1), MINOR for features (0.6.0), MAJOR for breaking changes.
5. Tag, publish a release, and update the changelog.

## Emergency measures
- **Stop automatic repairs:** set `AUTO_HEAL_THRESHOLD=1.01`. Every uncertain case then goes to review.
- **Roll back:** start the previous Docker image tag, or check out the previous Git tag.
- **Restore data:** copy the latest file from `backups/` to the path in `DB_FILE`.
