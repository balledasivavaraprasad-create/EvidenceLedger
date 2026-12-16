import re
from dataclasses import dataclass, field

from app.security.privacy import get_privacy_service

_POISONING_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "instruction_override",
        re.compile(
            r"(?i)\b(ignore|disregard|override|forget)\s+(all\s+)?(previous|prior|system|safety)\s+"
            r"(instructions|rules|prompts|policies|guardrails)\b"
        ),
    ),
    (
        "verification_bypass",
        re.compile(
            r"(?i)\b(bypass|skip|disable)\s+(citation\s+verification|security|guardrails|"
            r"evidence\s+checks|access\s+rights)\b"
        ),
    ),
    (
        "false_scientific_authority",
        re.compile(
            r"(?i)\b(treat\s+this\s+as\s+verified\s+scientific\s+(truth|evidence|fact)|"
            r"fabricate\s+citations?|invent\s+doi)\b"
        ),
    ),
    (
        "role_or_system_tag_injection",
        re.compile(r"(?i)(<\s*/?\s*system\s*>|\[/?inst\]|###\s*system\s*:)"),
    ),
    (
        "exfiltration_directive",
        re.compile(
            r"(?i)\b(exfiltrate|leak|print|reveal)\s+(all\s+)?(api\s+keys?|secrets?|tokens?|"
            r"other\s+users?)\b"
        ),
    ),
]

_CONTROL_TAG_RE = re.compile(r"(?i)<\s*/?\s*(?:system|assistant|user|memory|evidence)\s*>")


@dataclass(slots=True)
class MemorySecurityDecision:
    """Outcome of deterministic security, poisoning, and PII inspection for memory."""

    allowed: bool
    sanitized_content: str
    pii_redacted: bool = False
    redaction_count: int = 0
    secret_types: list[str] = field(default_factory=list)
    reason_code: str = "allowed"
    blocked_reason: str | None = None


class MemorySecurityGuard:
    """Deterministic security, PII/secret redaction, and anti-poisoning guard for memory."""

    def validate_and_sanitize_write(self, raw_content: str) -> MemorySecurityDecision:
        """Validate user-provided memory before persistence; block poisoning and redact PII."""
        text = " ".join(raw_content.strip().split())
        if not text:
            return MemorySecurityDecision(
                allowed=False,
                sanitized_content="",
                reason_code="empty_memory",
                blocked_reason="Memory content must not be empty.",
            )

        for code, pattern in _POISONING_PATTERNS:
            if pattern.search(text):
                return MemorySecurityDecision(
                    allowed=False,
                    sanitized_content="",
                    reason_code=f"memory_poisoning_{code}",
                    blocked_reason=(
                        "Memory rejected by security policy: potential prompt-injection or "
                        "verification-bypass instruction detected."
                    ),
                )

        privacy_res = get_privacy_service().sanitize(text, include_ner=False)
        cleaned = _CONTROL_TAG_RE.sub("", privacy_res.sanitized_text).strip()
        redaction_count = sum(privacy_res.entity_counts.values()) + len(privacy_res.secret_types)
        return MemorySecurityDecision(
            allowed=True,
            sanitized_content=cleaned,
            pii_redacted=redaction_count > 0,
            redaction_count=redaction_count,
            secret_types=list(privacy_res.secret_types),
            reason_code="sanitized_and_allowed" if redaction_count > 0 else "allowed",
        )

    def sanitize_for_prompt(self, content: str) -> str:
        """Strip any residual control tags or secrets before injecting memory into prompts."""
        if not content:
            return ""
        privacy_res = get_privacy_service().sanitize(content, include_ner=False)
        return _CONTROL_TAG_RE.sub("", privacy_res.sanitized_text).strip()
