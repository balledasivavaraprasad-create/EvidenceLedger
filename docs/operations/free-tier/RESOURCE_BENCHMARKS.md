# EvidenceLedger — 512 MB Free-Tier Resource Benchmarks

Measured inside `evidenceledger-backend-1` constrained to `mem_limit: 512m`, `cpus: 0.5` (`compose.yaml` + `compose.free.yaml`):

| Metric | Measured Result | Target / Limit |
| --- | --- | --- |
| Docker Image Size (`evidenceledger-backend`) | `1.39 GB` | Multi-stage `python:3.13-slim-bookworm` |
| Cold `app.main` Import (`MEMORY_LAZY_WARMUP=true`) | `1501 ms`, `230.4 MB` RSS | `< 5s` app import |
| Idle Container Memory | **`193.2 MiB`** (`0.20%` CPU) | `< 512 MiB` |
| Peak Container Memory (after Quick Research + Mem0 + 5 concurrent reads) | **`376.8 MiB`** (`0.39%` CPU) | `< 400–450 MiB` (`135.2 MiB` headroom) |
| Live Quick Research (`"What is PagedAttention?"` under `512m` / `0.5` CPU) | `8.83 s`, `status=completed`, `citations=4` | Functional at `$0/mo` |
| Simultaneous Deep + Quick Research (`512m` / `0.5` CPU) | Quick: `completed` (`11.42 s`, `3` cites); Deep: `insufficient_evidence` (`36.27 s`, `0` cites, PDFs gated by ClamAV fail-closed); **Peak RAM: `385.9 MiB / 512 MiB`** (`0.32%` CPU) | `< 400–450 MiB` (`126.1 MiB` headroom) |
| ClamAV (`evidenceledger-clamav-1`, local only) | `~1010.0 MiB` | Exceeds `512 MiB` (disabled + fail-closed on Render Free) |
