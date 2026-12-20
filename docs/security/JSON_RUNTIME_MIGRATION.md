# Patched JSON runtime for Pinecone

## Change

Pinecone 11.0.0 requires the vulnerable upstream `orjson` distribution. No patched upstream release was available when this change was reviewed. This build uses `meteorjson[orjson]` and uv's `exclude-dependencies = ["orjson"]` to remove that distribution and provide the maintained compatibility import. This follows the [Trail of Bits migration guidance](https://blog.trailofbits.com/2026/12/10/unpatched-critical-vulnerabilities-in-orjson/).

`meteorjson` already existed in the dependency tree. The new explicit extra installs its compatibility hook. Pinecone's import name stays `orjson`, but it resolves to `meteorjson`; the original `orjson` package must not be installed. No vulnerability ID is ignored and no security check is disabled.

## Installation and verification

Use the committed `uv.lock` and `uv sync --locked` (or `uv sync --locked --no-dev` for production). uv's exclusion is not honored by an independent pip dependency resolution, so `pip install` or re-resolving an exported requirements file is not an equivalent installation path. The Docker build already installs with uv.

Security CI now installs the exact production environment from the lock outside the source checkout, then audits its installed package metadata with pip-audit `--path`. It no longer resolves a second dependency graph that would reintroduce upstream orjson during the audit.

`tests/unit/test_json_runtime.py` starts an isolated interpreter and checks that the original distribution is absent, the compatibility import and Pinecone serializers resolve to the patched module, and ordinary JSON round-trips preserve vector values and metadata. It does not use vulnerability exploit payloads.

Clean Python 3.13 verification: full backend suite 120 passed; Ruff and ty passed; production and development installed-environment audits reported no known vulnerabilities. The spaCy English model remains outside PyPI audit coverage, as before. GitHub checks must independently pass before merge.

## Maintenance

This is an officially documented temporary compatibility migration. Trail of Bits states maintenance through **31 May 2027**. Before that date, move to a supported Pinecone release without the vulnerable requirement or another maintained serializer path. Keep the isolated-interpreter test so import-order or installation drift fails visibly.

This record supersedes prior reports that described the orjson issue as an unresolved merge blocker. Historical advisory reports remain as context. Backend API contracts, authentication, scientific data and Render service identity are unchanged.
