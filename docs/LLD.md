# Data and API plan
```mermaid
erDiagram
 User ||--o{ Session : holds
 User ||--o{ Document : owns
 Document ||--o{ Fact : supplies
 User ||--o{ Case : tracks
```
POST account and session commands. GET workspace returns metadata, decisions and derived ledger. POST documents and facts, update review status with history. GET original and report. Scope every request through authenticated owner. Contract generated at /openapi.json.
Test conservation under permutations, hostile files, expired sessions and cross-owner identifiers before browser smoke.
The ledger reserves exact references, then allocates the remaining confirmed credits by day and fact ID. Group and currency isolate settlements. Reference uniqueness spans periods within currency and kind. Case history stores document IDs as JSON. Ledger edges are derived per request. No separate results table.
