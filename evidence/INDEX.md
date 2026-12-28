# Jury navigation
Original project brief in [request.txt](request.txt). Operator follow-up was “continue”. See [model disclosure](MODEL_USAGE.md). Local branch amit began at 6072690. Use git show --stat followed by git show with any hash for changed files and patches.

| Task | Stage and evidence | Commit |
| --- | --- | --- |
| U1 | [Inspection](01-understand/README.md), problem and competitor research | b58ca18 |
| P1 | [Plan](02-plan/README.md), diagrams and security assumptions | bd93d43 |
| B1–B4 | [Build](03-build/README.md), pure matching, API, React and reports | 8214a77, cd9ff6b, df5be3d, 3ae612d |
| T1 | [Captured commands](04-test), [scenario coverage](../docs/TESTING.md) | 42b2bad and follow-up guard commit |
| D1 | [Before and after](05-debug), allocation and ambiguous CSV fixtures | 5a7473e |
| R1 | [Review](06-review/README.md), audits and guard checks | 42b2bad and follow-up guard commit |
| D2 | [Compose smoke](07-deploy), PostgreSQL and API restart | 42fba37 |
| A1 | [Automation](08-automate/README.md), workflow source only | 78f08df |

Use git log -1 -- backend/tests/test_support.py to resolve the guard commit. No external screenshots, user studies, model telemetry or hosted CI results were supplied. The working source tree and Git history are the evidence for code changes.
