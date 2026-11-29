# Requirements

## Functional requirements
| ID | The system shall... | Module |
|---|---|---|
| FR1 | run web test scripts automatically in a browser | M1 |
| FR2 | record an element fingerprint on every successful step | M2 |
| FR3 | detect when a step fails because an element cannot be found | M3 |
| FR4 | compare the stored fingerprint with current elements and rank candidates by confidence | M4 |
| FR5 | use the best match automatically when confidence meets the threshold, then retry the step | M5, M1 |
| FR6 | send low- and medium-confidence matches for human review and never hide a repair | M5, M6 |
| FR7 | produce a report of passed, failed, and healed steps with confidence scores | M6 |
| FR8 | measure results against a Selenium baseline | M7 |

## Non-functional requirements
| Quality | Requirement |
|---|---|
| Performance | Healing one element takes 2 seconds or less on a standard laptop |
| Usability | One configuration file and one command to run a suite |
| Reliability | False-heal rate of 10% or less; every repair logged |
| Scalability | Suites of 100+ tests; pages with about 2,000 elements |
| Security | No real data; no secrets in code; masked logs |
| Maintainability | Modules can change independently |
