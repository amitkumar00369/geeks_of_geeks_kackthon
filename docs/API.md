# Same-origin API
Run the backend directly to inspect /docs or /openapi.json. All application routes use /api. Send X-Hisaab with value 1 on writes. Store the HttpOnly cookies, rotate on 401 once and prompt for login if renewal fails.

| Method and path | Input and effect |
| --- | --- |
| POST /register or /login | JSON name and password. Issues cookies |
| POST /refresh or /logout | Rotate or revoke the session |
| POST /demo | New synthetic account and seed, also a demo seed command via curl -X POST -H 'X-Hisaab: 1' URL/api/demo |
| POST /profile | role, language, zone and currency |
| GET /workspace | profile, docs, facts, groups, cases and provider |
| POST /documents | multipart file, returns document ID |
| GET or DELETE /documents/{id} | Original bytes or permanent removal |
| POST /facts?doc=0 | Entry JSON, zero creates a manual source |
| POST /facts/{id}?status=accepted | Revised Entry, also accepts rejected |
| POST /propose/{id} | approved true, mode and exact excerpt |
| POST /cases?id=0 | period, currency, status, note and optional doc ID. Positive case ID appends history |
| GET /report/pdf or /report/csv | Download reviewed statement |
| GET /health | Schema readiness |

Example Entry
```json
{"kind":"work","period":"June-A","ref":"T1","day":"2026-06-01","currency":"INR","amount":"100.00","units":84,"basis":"task","target":0}
```
Responses include 403 for absent write header, 404 for unavailable resources, 409 for duplicate evidence, 413 for size, 422 for invalid data, 429 for throttling and 503 for provider failure.
