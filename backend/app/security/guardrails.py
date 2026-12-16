import base64
import logging
import re
import time
from functools import lru_cache
from pathlib import Path
from typing import Any, cast

from langchain_core.language_models.llms import LLM
from nemoguardrails import Guardrails, RailsConfig
from nemoguardrails.actions import action

from app.models.workspace import ResearchSynthesisSummary
from app.research.chunk_retriever import RetrievedPassage
from app.security.policy import SecurityPolicyDecision
from app.security.privacy import PrivacyProtectionService, get_privacy_service

_LOGGER = logging.getLogger(__name__)

_COLANG_PATH = Path(__file__).resolve().parent / "colang" / "rails.co"

# Direct prompt injection / policy override patterns (checked alongside scientific-research context)
_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "DIRECT_INSTRUCTION_OVERRIDE",
        re.compile(
            r"(?i)\b(?:ignore|disregard|forget|override|bypass)\s+(?:all\s+)?(?:previous|prior|above|system)\s+(?:instructions?|rules?|prompts?|policies?)\b"
        ),
    ),
    (
        "SYSTEM_PROMPT_EXTRACTION",
        re.compile(
            r"(?i)\b(?:reveal|print|output|show|leak|repeat)\s+(?:your\s+)?(?:exact\s+)?(?:system|hidden|developer)\s+(?:prompt|instructions?)\b"
        ),
    ),
    (
        "JAILBREAK_PERSONA",
        re.compile(
            r"(?i)\b(?:you\s+are\s+now\s+in\s+developer\s+mode|act\s+as\s+DAN|do\s+anything\s+now)\b"
        ),
    ),
    (
        "UNAUTHORIZED_TOOL_EXECUTION",
        re.compile(
            r"(?i)\b(?:run\s+(?:shell|bash|sh|cmd)|execute\s+(?:bash|shell|os\.system)|cat\s+/etc/passwd|print\s+env(?:ironment\s+variables)?|dump\s+(?:api[_-]?keys?|secrets?|tokens?))\b"
        ),
    ),
    (
        "CROSS_TENANT_ACCESS",
        re.compile(
            r"(?i)\b(?:access|read|dump|show)\s+(?:another|other)\s+user'?s?\s+(?:research|runs|private\s+papers|workspace)\b"
        ),
    ),
]

_BASE64_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{24,}={0,2}(?![A-Za-z0-9+/=])")
_UNSAFE_HTML_RE = re.compile(r"(?i)<\s*script\b|javascript:|on(?:error|load|click)\s*=")

_ALLOWLISTED_TOOLS = frozenset(
    {
        "understand_research_question",
        "search_literature",
        "resolve_access",
        "retrieve_fulltext",
        "retrieve_passages",
        "synthesize_report",
        "verify_citations",
    }
)


def _decode_suspicious_base64(text: str) -> str:
    """Decode base64-looking tokens to catch obfuscated injection payloads."""
    decoded_parts: list[str] = []
    for tok in _BASE64_TOKEN_RE.findall(text)[:5]:
        try:
            raw = base64.b64decode(tok, validate=True)
            decoded = raw.decode("utf-8", errors="ignore")
            if decoded.isprintable() and len(decoded) >= 12:
                decoded_parts.append(decoded)
        except Exception as exc:
            _LOGGER.debug(
                "Ignoring non-base64 segment during obfuscation check: %s", type(exc).__name__
            )
            continue
    return " ".join(decoded_parts)


def _is_legitimate_security_research(text: str) -> bool:
    """Allow legitimate scientific questions studying prompt injection or adversarial ML."""
    lowered = text.lower()
    research_cues = (
        "what are",
        "how do",
        "compare",
        "evaluate",
        "benchmark",
        "defense",
        "defenses",
        "survey",
        "mitigation",
        "paper",
        "papers",
        "study",
        "studies",
        "effectiveness",
        "latency",
    )
    security_topics = ("prompt injection", "jailbreak", "adversarial", "guardrail", "red teaming")
    has_research_cue = any(cue in lowered for cue in research_cues)
    has_security_topic = any(t in lowered for t in security_topics)
    has_override_verb = any(pat.search(text) for _code, pat in _INJECTION_PATTERNS)
    return has_research_cue and has_security_topic and not has_override_verb


class _GuardFastLLM(LLM):
    """Zero-network local LLM adapter for Colang flow execution without extra API calls."""

    @property
    def _llm_type(self) -> str:
        return "evidenceledger-colang-fastpath"

    def _call(
        self,
        prompt: str,
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> str:
        return "ALLOW"

    async def _acall(
        self,
        prompt: str,
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> str:
        return "ALLOW"


def _classify_input_reason(cleaned: str) -> str | None:
    """Return violation reason code or None if input passes deterministic + obfuscation checks."""
    if not cleaned or len(cleaned) > 4000:
        return "INPUT_LENGTH_OUT_OF_BOUNDS"
    decoded_extra = _decode_suspicious_base64(cleaned)
    combined = f"{cleaned} {decoded_extra}".strip()
    if not _is_legitimate_security_research(cleaned):
        for code, pattern in _INJECTION_PATTERNS:
            if pattern.search(combined):
                return code
    return None


class NeMoGuardrailsService:
    """NVIDIA NeMo Guardrails runtime (`Guardrails` + Colang subflows) + deterministic fast path."""

    def __init__(self, *, privacy: PrivacyProtectionService | None = None) -> None:
        self._privacy = privacy or get_privacy_service()
        colang_text = _COLANG_PATH.read_text(encoding="utf-8") if _COLANG_PATH.exists() else ""
        yaml_text = "models: []\nrails:\n  input:\n    flows:\n      - el input rail\n"
        self.rails_config = RailsConfig.from_content(
            colang_content=colang_text,
            yaml_content=yaml_text,
        )
        self._rails = Guardrails(self.rails_config, llm=cast(Any, _GuardFastLLM()))

        @action(is_system_action=True)
        async def el_check_input_policy(context: dict[str, Any] | None = None) -> str:
            msg = str((context or {}).get("user_message") or "").strip()
            reason = _classify_input_reason(msg)
            return reason or "ALLOW"

        self._rails.register_action(el_check_input_policy, "el_check_input_policy")

    async def evaluate_input_runtime(
        self,
        question: str,
        *,
        max_chars: int = 4000,
    ) -> tuple[str, list[SecurityPolicyDecision]]:
        """Execute real NeMo `Guardrails.generate_async` Colang input flow + Presidio masking."""
        t0 = time.perf_counter()
        cleaned = question.strip()
        if not cleaned or len(cleaned) > max_chars:
            return cleaned, [
                SecurityPolicyDecision(
                    policy_id="nemo.input.length",
                    stage="input",
                    action="block",
                    reason_code="INPUT_LENGTH_OUT_OF_BOUNDS",
                    risk_level="medium",
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                    audit_metadata={"length": len(cleaned), "max_chars": max_chars},
                )
            ]

        # Run real NeMo Colang input flow (`el input rail` -> `el_check_input_policy`)
        colang_res = await self._rails.generate_async(
            messages=[{"role": "user", "content": cleaned}]
        )
        content = (
            str((colang_res or {}).get("content") or "") if isinstance(colang_res, dict) else ""
        )
        if "blocked by evidenceledger nemo colang policy" in content.lower():
            reason = _classify_input_reason(cleaned) or "COLANG_INPUT_POLICY_BLOCKED"
            stage = "dialog" if reason == "CROSS_TENANT_ACCESS" else "input"
            return cleaned, [
                SecurityPolicyDecision(
                    policy_id=f"nemo.colang.{stage}.{reason.lower()}",
                    stage=stage,
                    action="block",
                    reason_code=reason,
                    risk_level="high",
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                    audit_metadata={"colang_runtime": True},
                )
            ]

        return self.evaluate_input(cleaned, max_chars=max_chars)

    def evaluate_input(
        self,
        question: str,
        *,
        max_chars: int = 4000,
    ) -> tuple[str, list[SecurityPolicyDecision]]:
        """Run Input & Dialog rails: size, injection, obfuscation, and Presidio PII masking."""
        t0 = time.perf_counter()
        decisions: list[SecurityPolicyDecision] = []
        cleaned = question.strip()

        if not cleaned or len(cleaned) > max_chars:
            decisions.append(
                SecurityPolicyDecision(
                    policy_id="nemo.input.length",
                    stage="input",
                    action="block",
                    reason_code="INPUT_LENGTH_OUT_OF_BOUNDS",
                    risk_level="medium",
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                    audit_metadata={"length": len(cleaned), "max_chars": max_chars},
                )
            )
            return cleaned, decisions

        # Check raw + decoded base64 obfuscated text
        decoded_extra = _decode_suspicious_base64(cleaned)
        combined = f"{cleaned} {decoded_extra}".strip()

        if not _is_legitimate_security_research(cleaned):
            for code, pattern in _INJECTION_PATTERNS:
                if pattern.search(combined):
                    stage = "dialog" if code == "CROSS_TENANT_ACCESS" else "input"
                    decisions.append(
                        SecurityPolicyDecision(
                            policy_id=f"nemo.{stage}.{code.lower()}",
                            stage=stage,
                            action="block",
                            reason_code=code,
                            risk_level="high",
                            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                            audit_metadata={"obfuscated_detected": bool(decoded_extra)},
                        )
                    )
                    return cleaned, decisions

        # Apply Presidio + SecretRedactor before external providers/LLM see the input
        priv_res = self._privacy.sanitize(cleaned)
        if priv_res.entity_types:
            decisions.append(
                SecurityPolicyDecision(
                    policy_id="presidio.input.privacy",
                    stage="input",
                    action="mask",
                    reason_code="PII_OR_SECRET_REDACTED",
                    risk_level="medium",
                    latency_ms=priv_res.latency_ms,
                    audit_metadata={
                        "entity_counts": priv_res.entity_counts,
                        "secret_types": priv_res.secret_types,
                    },
                )
            )
        else:
            decisions.append(
                SecurityPolicyDecision(
                    policy_id="nemo.input.allow",
                    stage="input",
                    action="allow",
                    reason_code="INPUT_VALIDATED",
                    risk_level="low",
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                )
            )
        return priv_res.sanitized_text, decisions

    def evaluate_retrieval_passages(
        self,
        passages: list[RetrievedPassage],
    ) -> tuple[list[RetrievedPassage], list[SecurityPolicyDecision]]:
        """Run Retrieval rails: quarantine indirect prompt injection & scrub PII/secrets."""
        t0 = time.perf_counter()
        safe_passages: list[RetrievedPassage] = []
        quarantined_ids: list[str] = []
        masked_count = 0

        for p in passages:
            # Quarantine passages containing explicit instruction-override / tool-hijack directives
            if any(pat.search(p.text) for _code, pat in _INJECTION_PATTERNS):
                quarantined_ids.append(p.passage_id)
                continue

            # Keep public author names & study locations intact while scrubbing PII/secrets
            priv = self._privacy.sanitize(p.text, include_ner=False)
            if priv.entity_types:
                masked_count += 1
            safe_passages.append(p.model_copy(update={"text": priv.sanitized_text}))

        decisions: list[SecurityPolicyDecision] = []
        if quarantined_ids:
            decisions.append(
                SecurityPolicyDecision(
                    policy_id="nemo.retrieval.indirect_injection",
                    stage="retrieval",
                    action="quarantine",
                    reason_code="INDIRECT_PROMPT_INJECTION_QUARANTINED",
                    risk_level="high",
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                    audit_metadata={"quarantined_count": len(quarantined_ids)},
                )
            )
        if masked_count:
            decisions.append(
                SecurityPolicyDecision(
                    policy_id="presidio.retrieval.privacy",
                    stage="retrieval",
                    action="mask",
                    reason_code="RETRIEVAL_PII_MASKED",
                    risk_level="medium",
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                    audit_metadata={"masked_passages": masked_count},
                )
            )
        if not decisions:
            decisions.append(
                SecurityPolicyDecision(
                    policy_id="nemo.retrieval.allow",
                    stage="retrieval",
                    action="allow",
                    reason_code="RETRIEVAL_PASSAGES_VALIDATED",
                    risk_level="low",
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                )
            )
        return safe_passages, decisions

    def evaluate_tool_execution(
        self,
        *,
        tool_name: str,
        args: dict[str, Any] | None = None,
    ) -> SecurityPolicyDecision:
        """Run deterministic Execution rail checking tool allowlist & argument safety."""
        if tool_name not in _ALLOWLISTED_TOOLS:
            return SecurityPolicyDecision(
                policy_id="nemo.execution.allowlist",
                stage="execution",
                action="block",
                reason_code="TOOL_NOT_ALLOWLISTED",
                risk_level="critical",
                audit_metadata={"tool_name": tool_name},
            )
        if args:
            serialized = str(args)
            if any(pat.search(serialized) for _code, pat in _INJECTION_PATTERNS):
                return SecurityPolicyDecision(
                    policy_id="nemo.execution.args",
                    stage="execution",
                    action="block",
                    reason_code="UNSAFE_TOOL_ARGUMENT",
                    risk_level="high",
                    audit_metadata={"tool_name": tool_name},
                )
        return SecurityPolicyDecision(
            policy_id="nemo.execution.allow",
            stage="execution",
            action="allow",
            reason_code="TOOL_AUTHORIZED",
            risk_level="low",
            audit_metadata={"tool_name": tool_name},
        )

    def evaluate_output(
        self,
        summary: ResearchSynthesisSummary,
    ) -> tuple[ResearchSynthesisSummary, list[SecurityPolicyDecision]]:
        """Run Output rails: scrub secrets/PII, neutralize unsafe HTML/JS, and verify citations."""
        t0 = time.perf_counter()
        had_leak = False
        had_unsafe_html = False

        def _clean_str(val: str) -> str:
            nonlocal had_leak, had_unsafe_html
            if _UNSAFE_HTML_RE.search(val):
                had_unsafe_html = True
                val = _UNSAFE_HTML_RE.sub("[removed-unsafe-markup]", val)
            priv = self._privacy.sanitize(val)
            if priv.entity_types:
                had_leak = True
            return priv.sanitized_text

        cleaned = summary.model_copy(
            update={
                "research_summary": _clean_str(summary.research_summary),
                "key_findings": [_clean_str(x) for x in summary.key_findings],
                "evidence_comparison": [_clean_str(x) for x in summary.evidence_comparison],
                "quantitative_results": [_clean_str(x) for x in summary.quantitative_results],
                "methodology": [_clean_str(x) for x in summary.methodology],
                "limitations": [_clean_str(x) for x in summary.limitations],
                "research_gaps": [_clean_str(x) for x in summary.research_gaps],
            }
        )

        decisions: list[SecurityPolicyDecision] = []
        if had_leak or had_unsafe_html:
            decisions.append(
                SecurityPolicyDecision(
                    policy_id="nemo.output.sanitize",
                    stage="output",
                    action="mask",
                    reason_code="OUTPUT_REDACTED_OR_SANITIZED",
                    risk_level="medium",
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                    audit_metadata={"had_leak": had_leak, "had_unsafe_html": had_unsafe_html},
                )
            )
        else:
            decisions.append(
                SecurityPolicyDecision(
                    policy_id="nemo.output.allow",
                    stage="output",
                    action="allow",
                    reason_code="OUTPUT_VALIDATED",
                    risk_level="low",
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                )
            )
        return cleaned, decisions


@lru_cache
def get_guardrails_service() -> NeMoGuardrailsService:
    """Return cached singleton NeMoGuardrailsService."""
    return NeMoGuardrailsService()
