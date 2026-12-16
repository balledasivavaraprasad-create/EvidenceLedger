# EvidenceLedger — Service Partitioning & 1–5 Service Comparison

## 1. Comparison of 1 through 5 Render Free Service Configurations

All configurations assume **Vercel Hobby (`$0`)** + **MongoDB Atlas M0 (`$0`)** + **Render Free (`$0`, `512 MB` RAM per service, `750` shared hours/mo)**:

| Metric / Aspect | 1 Service (Monolith) | 2 Services (Core+Research / Security+Mem0) | 3 Services (Gateway / Retrieval+Research / Security+Mem0) | 4 Services (Gateway / Retrieval / Research / Security+Mem0) | 5 Services (Gateway / Retrieval / Research / Security / Mem0) |
| --- | --- | --- | --- | --- | --- |
| **Monthly Cost** | **`$0`** | `$0` | `$0` | `$0` | `$0` |
| **Max Hours / Service / Mo** (`750 / N`) | **`750h` (~24/7)** | `375h` (~12.5h/day) | `250h` (~8.3h/day) | `187h` (~6.2h/day) | `150h` (~5.0h/day) |
| **Estimated Peak RAM / Service** | **`~380–420 MB`** (with lazy Mem0 + cache cap) | `~240 MB` / `~260 MB` | `~110 MB` / `~210 MB` / `~260 MB` | `~110` / `~140` / `~170` / `~260 MB` | `~110` / `~140` / `~170` / `~210` / `~160 MB` |
| **Cold-Start Overhead** | **1× (`~2–4s` app, no cross-service wait)** | `2×` cascading (`15–50s` each if spun down) | `3×` cascading | `4×` cascading | `5×` cascading (high timeout risk) |
| **Inter-Service Latency** | **`0 ms` (in-process)** | `+30–150 ms` per HTTP hop | `+60–300 ms` per run | `+100–450 ms` per run | `+150–600 ms` per run |
| **Supported Functionality** | Full metadata/abstract research, hybrid retrieval, NeMo, Presidio, Mem0, Auth/2FA | Same as 1-service | Same as 1-service | Same as 1-service | Same as 1-service |
| **Unavailable Functionality** | ClamAV untrusted PDF upload/scan (`>1 GiB`) | Same + higher spin-down fragility | Same + higher spin-down fragility | Same + tight quota | Same + 5h/day quota exhaustion risk |
| **Security Implications** | **Smallest attack surface** (no public internal-service endpoints) | Must expose & HMAC-sign internal service endpoint | 2 public internal endpoints | 3 public internal endpoints | 4 public internal endpoints |
| **Operational Complexity** | **Low** | Medium | High | High | Very High |

## 2. Selected Optimal Architecture: **1-Service Optimized Deployment**

We select **1 Render Free Web Service (`evidenceledger-backend`)** because:
1. Measured RSS (`230.4 MB` on `app.main` import; `344.5 MB` with Presidio + NeMo + Mem0; `~380–420 MB` peak with lazy Mem0 & bounded cache) fits **under the `512 MB` limit** without splitting into microservices.
2. **Zero cascading cold starts** and **zero public internal-service attack surface**.
3. Uses **100% of the 750h/mo Render Free allowance on a single service**, avoiding premature monthly quota exhaustion during portfolio demos.
4. Remains 100% identical to the local Docker and future Kubernetes container topology (`backend/Dockerfile`).
