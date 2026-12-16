# EvidenceLedger — Free-Tier Deployment Acceptance Checklist

## Local `512m` Verification (Completed in Phase E)
- [x] `evidenceledger-backend-1` boots under `mem_limit: 512m`, `cpus: 0.5` (`193.2 MiB` idle)
- [x] `CLAMAV_UNAVAILABLE_FAIL_CLOSED` enforced when `ENABLE_CLAMAV=false` + `REQUIRE_CLAMAV_FOR_UPLOADS=true`
- [x] Live Quick Research completes under `512m` (`8.83s`, `4` citations, `completed`)
- [x] Peak RSS under research + Mem0 + 5 concurrent requests: `376.8 MiB / 512 MiB`

## Post-Deployment Hosted Checks (To Run After Manual Provisioning)
- [ ] `GET https://<render-url>/api/v1/health/ready` returns `{"status":"ready","database":"connected"}`
- [ ] Registration, SMTP verification, login, 2FA TOTP, and refresh cookies work from Vercel domain
- [ ] Quick & Deep Research SSE streaming + cancellation + spin-down recovery
- [ ] Mem0 explicit write, search, cross-user isolation, and cascade delete
- [ ] Desktop & mobile UI responsiveness and cold-start loading states
- [ ] Langfuse trace delivery with PII/secrets redacted
