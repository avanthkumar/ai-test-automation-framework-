# AI-Powered Test Automation Framework for Web Applications

MSIT 5910 Capstone Project - Avanth Kumar Gundu

A proof-of-concept framework that recognizes web elements using saved "fingerprints",
detects when a UI change breaks a locator, and repairs the test using a similarity score
plus a machine learning model. Every repair is logged for human review.

## Folder structure
| Folder | Contents |
|---|---|
| `src/` | Source code for modules M1-M7 |
| `tests/` | Unit tests and sample test suites |
| `docs/` | Proposal, requirements, technical report |
| `design/` | Architecture diagrams |
| `data/` | Synthetic fingerprints and UI-change scenarios (no real data) |

## Modules
M1 Test Execution, M2 Fingerprint Capture, M3 Failure Detection, M4 AI Healing Engine,
M5 Decision and Review, M6 Reporting, M7 Evaluation. See `design/architecture.png`.

## Branching
- `main`: stable, submitted work (tagged per submission)
- `develop`: integration of finished features
- `feature/*`, `docs/*`: short-lived task branches merged by pull request

## Commit messages
Conventional Commits style, naming the requirement, e.g. `feat(M4): add similarity scoring (FR4)`.

## Status
Design phase complete (v0.1-design). Prototype development starts in week 7.
