# Test report
Recorded in [04-test](../evidence/04-test). Backend pytest exercised 122 tests, including one Hypothesis property with 500 examples. 89% application statement coverage. No pytest skips, one Starlette test-client deprecation warning. Ruff covers app. Mypy checks domain, report and providers. Tests use SQLite except the Compose smoke. See logs for elapsed time and exit codes.
## Scenario map
| Brief | Reproduction |
| --- | --- |
| 01–03 | test_gap and synthetic workspace |
| 04–07 | concurrent PNG duplicates, split and pooled receipts, distinct equal payments |
| 08–09 | threshold and disputed bonus. Conflicting terms are held for review |
| 10–12 | correction of simulated 7500 to 750, ISO constraints and tiny blank PNG. No real OCR misread benchmark |
| 13–14 | corrupt PDF, unsupported extension and header validation |
| 15–18 | simulated network, 429, malformed JSON, injected instructions and unsupported amount |
| 19–23 | foreign original, mutation and case access, deletion, duplicate race, invalid amounts and session expiry |
| 24 | Hindi payment and deduction text with mocked completions. Live Hindi OCR quality unmeasured |
| 25–26 | 390×844 Playwright demo and registration flow. PDF and CSV checked for the demo difference |
| 27–28 | fresh dependency environments and Compose build. Verified PostgreSQL state across API restart on same host. No separate clean PC |

## Provider guard
From backend set PYTHONPATH to . and run uv run python tests/evaluate.py. Six scripted completions with six evaluated fields on each gold record. After tightening kind checks, 6 true positives, 0 false positives, 6 false negatives. The rejected wrong-kind proposal counts as a missed expected row. This tests filtering only. The revised fixture explicitly includes the word payment, so the two runs are not directly comparable. Neither measures model accuracy.

## Performance
See [local smoke](../evidence/07-deploy/smoke.txt). Single observations on a Windows Docker Desktop host. API times include local HTTP. Parser and matching times are in-process Python. No production throughput guarantee. Run commands in README and DEPLOY to reproduce.

## Responsive layout
From frontend run npm run e2e with all three Playwright engines installed. Three workflows run per engine. Chromium and WebKit emulate mobile touch. Firefox uses resized desktop windows. Check the landing page at 320 px, the dashboard at ten sizes from 320 to 1920 px including phone landscape, and evidence, reconciliation, reports and settings at five widths. Assertions cover navigation, page and panel overflow. Original Chromium failure at 320 px showed navigation 349 px wide in a 295 px container. Physical iOS, Android and macOS testing remains pending.
