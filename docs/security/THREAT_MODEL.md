# EvidenceLedger V2 — Threat Model

## 1. Protected Assets
- **User & Session Credentials**: Argon2id password hashes, JWT signing keys, HTTP-only session cookies, CSRF tokens, TOTP secrets.
- **External API Secrets**: `GEMINI_API_KEY`, `PINECONE_API_KEY`, `OPENALEX_API_KEY`, `SMTP_PASSWORD`.
- **Private & Public Research Corpora**: MongoDB `papers`, `document_chunks`, `research_runs`, `paper_access_rights`, and Pinecone `public-corpus` / `user-{id}` namespaces.
- **Scientific Integrity**: Verifiable claim-to-passage provenance, retraction flags, and citation identifiers.

## 2. Trust Boundaries
1. **Browser ↔ FastAPI API**: Untrusted user inputs, CSRF tokens, and cookies.
2. **FastAPI ↔ MongoDB / Pinecone**: Server-controlled namespaces (`public-corpus`, `user-{id}`) and MongoDB canonical ownership/retraction revalidation.
3. **Research Harness ↔ External Providers / LLMs**: Untrusted scholarly XML/PDF documents and metadata; outbound privacy boundary enforced via Presidio + SecretRedactor before Gemini/Pinecone calls.
4. **Artifact Downloader ↔ Remote Publishers**: Untrusted URLs, redirects, and binary files; enforced via DNS-resolved SSRF checks, MIME/magic-byte verification, EICAR/active-content/ClamAV scanning, and `defusedxml`.

## 3. Primary Attackers & Surfaces
- Malicious authenticated users attempting prompt injection, system prompt extraction, cross-tenant IDOR, or oversized payloads.
- Poisoned external papers/abstracts containing indirect prompt injection, XXE (`<!ENTITY`), or active PDF `/JavaScript`.
- Misconfigured redirects or DNS-rebinding targets attempting SSRF to `127.0.0.1` or `169.254.169.254`.
