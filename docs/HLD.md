# Worker journey
```mermaid
flowchart LR
 Account --> Upload --> Preview --> Review --> Ledger
 Upload --> OCR --> Review
 Review --> Correction --> Review
 Ledger --> Report
 Ledger --> Case --> Followup
```
First deliver manual and CSV capture. Next add scanned slips and optional extraction. Keep review available during outages.
