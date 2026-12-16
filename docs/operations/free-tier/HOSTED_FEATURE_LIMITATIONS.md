# EvidenceLedger — Hosted Free-Tier Feature Limitations

| Feature | Free-Tier Status | Reason & Behaviour |
| --- | --- | --- |
| **Untrusted Document / PDF Upload & Malware Scan** | **Disabled (Fail-Closed)** | ClamAV uses `~1010 MiB` RAM, exceeding Render Free's `512 MB` limit. `REQUIRE_CLAMAV_FOR_UPLOADS=true` rejects untrusted uploads (`CLAMAV_UNAVAILABLE_FAIL_CLOSED`) rather than bypassing malware scanning. |
| **Metadata & Abstract Literature Research** | **Fully Operational** | 7-provider search, deduplication, rights resolution, hybrid retrieval, grounded synthesis, and citation verification work normally. |
| **Cold Starts & Spin-Down** | **Expected (`15–50s`)** | Render Free spins down after ~15 min idle; first request after spin-down incurs cold-start latency. |
| **Ephemeral Filesystem** | **No Persistent Disk** | All durable data (users, runs, checkpoints, citations, memories) persists in MongoDB Atlas M0 + Pinecone. |
| **Unattended Long Background Runs** | **Spin-Down Bounded** | `DurableResearchWorker` reclaims stale interrupted runs on restart (`reclaim_stale_runs`). |
| **`RB-02` (`orjson 3.13.0`)** | **Unresolved Upstream** | Acceptable for restricted portfolio demo only; public production remains blocked. |
