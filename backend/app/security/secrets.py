import math
import re
from functools import lru_cache

from pydantic import Field

from app.models.common import StrictModel

_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("GEMINI_API_KEY", re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")),
    ("PINECONE_API_KEY", re.compile(r"\bpcsk_[A-Za-z0-9_-]{20,}\b")),
    ("OPENAI_OR_SK_KEY", re.compile(r"\bsk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{16,}\b")),
    ("GITHUB_TOKEN", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("GITHUB_PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{24,}\b")),
    ("AWS_ACCESS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (
        "PRIVATE_KEY",
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"
        ),
    ),
    (
        "DB_CONNECTION_URI",
        re.compile(
            r"\b(?:mongodb(?:\+srv)?|postgres(?:ql)?|mysql|redis)://[^:\s]+:[^@\s]+@[^\s]+",
            re.IGNORECASE,
        ),
    ),
    (
        "JWT_TOKEN",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    ),
    (
        "AUTH_HEADER",
        re.compile(r"(?i)(?:authorization\s*:\s*bearer|x-api-key\s*:)\s*[A-Za-z0-9._-]{12,}"),
    ),
    (
        "COOKIE_SECRET",
        re.compile(r"(?i)(?:session|el_access|el_refresh|smtp_password)\s*[=:]\s*[^\s;]{10,}"),
    ),
]

_CONTEXT_SECRET_RE = re.compile(
    r"(?i)\b(?:api[_-]?key|secret[_-]?key|password|passwd|auth[_-]?token|client[_-]?secret)\s*[=:]\s*['\"]?([A-Za-z0-9._/+=-]{14,})['\"]?"
)


def _shannon_entropy(value: str) -> float:
    if not value:
        return 0.0
    freq = {ch: value.count(ch) for ch in set(value)}
    length = len(value)
    return -sum((c / length) * math.log2(c / length) for c in freq.values())


class SecretScanResult(StrictModel):
    """Result of deterministic runtime secret detection & redaction."""

    redacted_text: str
    secret_types: list[str] = Field(default_factory=list)
    redaction_count: int = 0


class SecretRedactor:
    """Fast deterministic secret detector & redactor (never sends secrets to external LLMs)."""

    def redact(self, text: str) -> SecretScanResult:
        if not text:
            return SecretScanResult(redacted_text="")

        cleaned = text
        found_types: set[str] = set()
        total = 0

        for label, pattern in _SECRET_PATTERNS:
            matches = pattern.findall(cleaned)
            if matches:
                found_types.add(label)
                total += len(matches)
                cleaned = pattern.sub(f"<REDACTED_{label}>", cleaned)

        def _replace_contextual(match: re.Match[str]) -> str:
            nonlocal total
            candidate = match.group(1)
            if _shannon_entropy(candidate) >= 3.2:
                found_types.add("HIGH_ENTROPY_CREDENTIAL")
                total += 1
                return match.group(0).replace(candidate, "<REDACTED_CREDENTIAL>")
            return match.group(0)

        cleaned = _CONTEXT_SECRET_RE.sub(_replace_contextual, cleaned)

        return SecretScanResult(
            redacted_text=cleaned,
            secret_types=sorted(found_types),
            redaction_count=total,
        )


@lru_cache
def get_secret_redactor() -> SecretRedactor:
    return SecretRedactor()
