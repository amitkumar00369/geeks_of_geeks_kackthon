# Decisions
1. One API and same-origin client reduce deployment and cookie complexity. PostgreSQL owns documents as binary and related rows so deletion and ingestion are transactional. SQLite for isolated smoke runs.
2. Recompute from accepted facts. Group by settlement reference and currency. Never apply loose date matches automatically. Use integer minor units. Ambiguous identity blocks allocation.
3. Synchronous bounded extraction suits small slips. Reject large batches. No queue until latency measurements justify it. Optional models propose rows only.
