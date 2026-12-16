# EvidenceLedger — Future Kubernetes Migration Path

EvidenceLedger's container architecture ([backend/Dockerfile](../../../backend/Dockerfile)) uses standard OCI conventions with **zero Render- or Vercel-specific code dependencies**, enabling straightforward migration to Kubernetes when traffic/SLA justifies it:

1. **Backend & Worker:** Convert `evidenceledger-backend` into a Kubernetes `Deployment` (API) + separate worker `Deployment` (or single pod initially) with `livenessProbe` (`/api/v1/health/live`), `readinessProbe` (`/api/v1/health/ready`), and a `PersistentVolumeClaim` at `/app/data/artifacts`.
2. **ClamAV:** Deploy `clamav/clamav-debian:latest` as an internal `Deployment` + `ClusterIP` `Service` (`clamav:3310`, `1.5 GiB` memory limit) and set `ENABLE_CLAMAV=true`.
3. **Secrets & Config:** Move `render.free.yaml` / `render.yaml` env vars into Kubernetes `ConfigMap` + `Secret` / External Secrets Operator.
4. **Ingress & TLS:** Route `api.<domain>` to the backend `Service` via Ingress/Gateway API with TLS and SSE proxy buffering disabled.
