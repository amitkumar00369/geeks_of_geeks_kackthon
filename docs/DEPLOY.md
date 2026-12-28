# Release runbook
Use README for Windows and Linux setup. Compose binds nginx to loopback, proxies /api to the non-root Python container, applies Alembic on startup and waits on PostgreSQL. Test from root with backend dependencies installed.
```powershell
$env:PYTHONPATH="backend"
backend/.venv/Scripts/python.exe tests/smoke.py
```
On Linux use `PYTHONPATH=backend backend/.venv/bin/python tests/smoke.py`. This seeds one isolated synthetic account on the default port. The optional --restart restarts the local API, so reserve it for isolated testing.
Before deployment back up and test restore of PostgreSQL. Use a restricted application role, TLS terminator, HTTPS=1, proxy limits, secret manager, patch policy, storage retention, isolated OCR and reviewed licensing. Recover by restoring a tested snapshot to a separate database and switching to the matching release. No remote release authorized.

## Optional extraction
Default AI_PROVIDER=off. Never commit .env. For Groq set AI_PROVIDER=groq, GROQ_API_KEY and AI_MODEL. [Groq catalog](https://console.groq.com/docs/model/openai/gpt-oss-20b) lists openai/gpt-oss-20b, [Apache 2.0 weights](https://openai.com/index/introducing-gpt-oss/). The observed [rate table](https://console.groq.com/docs/rate-limits) lists 10 requests/minute, 100/day, 8K tokens/minute and 200K/day for the free tier. Verify your dashboard and data terms before enabling. No account quota or live response was tested.
For local inference set AI_PROVIDER=ollama, AI_MODEL to an installed JSON-capable model and OLLAMA_URL to its trusted base URL. The adapter appends /v1/chat/completions. Compose defaults to host.docker.internal. Recreate API after changing configuration.
Only regular accounts can request proposals. Select a contiguous excerpt and confirm the exact provider and text. Basic email and numeric masking is incomplete. Cancel if sensitive. Quotes and selected fields are checked, pending proposals still need human review. Provider failure leaves manual entry available.
