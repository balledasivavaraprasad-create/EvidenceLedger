# EvidenceLedger — Phase 4 Benchmarks

## Live Docker Benchmark Progression

| Metric | Phase 3.5 Baseline (`n=20`) | Phase 4 Initial (`n=20`, retired 2.5 in chain) | Phase 4 Final (`n=10`, verified 3.5/3.1 chain) |
|---|---:|---:|---:|
| **API Ack p50** | 4.0 ms | 4.6 ms | **2.9 ms** |
| **First Progress Event p50** | 0.85 s | 0.61 s | **0.61 s** (`0.06–0.08 s` warm) |
| **Quick Research p50** | 16.29 s | 14.66 s | **11.49 s** (`6.53–8.58 s` indexed) |
| **Quick Research p95** | 51.81 s | 45.11 s | **16.34 s (-68.5%)** |
| **Overall p95** | 51.81 s | 45.11 s | **17.92 s (-65.4%)** |
| **AI Synthesis Availability** | 70.0% | 55.0% | **100.0%** (`0` failed) |
| **Average Total Tokens** | 3,824.4 | 2,960.4 | **3,240.1** (`1,289` on simple) |
| **Backend Container RSS** | 503.9 MiB | 383.9 MiB | **302.6 MiB (-40.0%)** |
