import re
from dataclasses import dataclass, field

from app.models.memory import MemoryCategory

_CONTINUITY_PATTERNS: list[re.Pattern[str]] = [
    re.compile(
        r"(?i)\b(continue|resume|pick\s+up|follow\s+up\s+on)\s+"
        r"(my\s+|our\s+|the\s+)?(previous|last|earlier|prior)\s+"
        r"(research|run|study|analysis|comparison|investigation|work)\b"
    ),
    re.compile(
        r"(?i)\b(what\s+did\s+(i|we)\s+find\s+(earlier|last\s+time|previously)|"
        r"compare\s+with\s+(my|our)\s+(previous|last|earlier)\s+(run|research|results?)|"
        r"based\s+on\s+my\s+(earlier|previous)\s+(research|notes?))\b"
    ),
    re.compile(r"(?i)\b(as\s+we\s+discussed|from\s+my\s+saved\s+notes?)\b"),
]

_PREFERENCE_READ_PATTERNS: list[re.Pattern[str]] = [
    re.compile(
        r"(?i)\b(using\s+my\s+(preferred|usual|saved)|"
        r"with\s+my\s+(preferred|default|usual)|"
        r"according\s+to\s+my\s+(preferences?|notes?)|"
        r"for\s+my\s+(hardware|setup|cluster|workload))\b"
    ),
]

_EXPLICIT_NOTE_WRITE_RE = re.compile(
    r"(?i)^(?:please\s+)?(?:save\s+(?:this\s+)?note|add\s+note|note\s+to\s+self|"
    r"remember\s+note)\s*[:\-]?\s*(.+)$"
)
_EXPLICIT_PREF_WRITE_RE = re.compile(
    r"(?i)^(?:please\s+)?(?:remember\s+(?:that\s+)?|"
    r"save\s+(?:my\s+)?preference\s*[:\-]?\s*|"
    r"from\s+now\s+on\s+(?:always\s+)?|"
    r"always\s+use\s+)(.+)$"
)


def infer_preference_key(content: str) -> str | None:
    """Infer a stable preference key for deterministic conflict supersession."""
    lower = content.lower()
    if any(tok in lower for tok in ("tpot", "ttft", "itl", "throughput", "latency", "metric")):
        return "preferred_metric"
    if any(tok in lower for tok in ("h100", "a100", "b200", "mi300", "gpu", "hardware")):
        return "preferred_hardware"
    if any(tok in lower for tok in ("fp8", "fp16", "bf16", "int4", "int8", "precision", "awq")):
        return "preferred_precision"
    if any(tok in lower for tok in ("table", "bullet", "concise", "format", "markdown")):
        return "output_format"
    return None


@dataclass(slots=True)
class MemoryRouteDecision:
    """Deterministic routing decision for whether to read or explicitly write memory."""

    should_read: bool
    categories: list[MemoryCategory] = field(default_factory=list)
    continuity_requested: bool = False
    explicit_write_intent: bool = False
    extracted_write_content: str | None = None
    extracted_write_category: MemoryCategory | None = None
    extracted_write_key: str | None = None
    reason: str = "no_memory_needed"


class MemoryRouter:
    """Deterministic sub-millisecond router deciding memory read/write necessity."""

    def route(self, query: str, *, has_project_context: bool = False) -> MemoryRouteDecision:
        """Route a user query without making any LLM calls."""
        cleaned = " ".join(query.strip().split())
        if not cleaned:
            return MemoryRouteDecision(should_read=False, reason="empty_query")

        note_match = _EXPLICIT_NOTE_WRITE_RE.match(cleaned)
        if note_match:
            body = note_match.group(1).strip()
            return MemoryRouteDecision(
                should_read=False,
                explicit_write_intent=True,
                extracted_write_content=body,
                extracted_write_category="saved_notes",
                reason="explicit_save_note_command",
            )

        pref_match = _EXPLICIT_PREF_WRITE_RE.match(cleaned)
        if pref_match:
            body = pref_match.group(1).strip()
            return MemoryRouteDecision(
                should_read=False,
                explicit_write_intent=True,
                extracted_write_content=body,
                extracted_write_category="personal_preferences",
                extracted_write_key=infer_preference_key(body),
                reason="explicit_save_preference_command",
            )

        if any(pat.search(cleaned) for pat in _CONTINUITY_PATTERNS):
            return MemoryRouteDecision(
                should_read=True,
                categories=["research_history", "personal_preferences", "saved_notes"],
                continuity_requested=True,
                reason="continuity_requested",
            )

        if any(pat.search(cleaned) for pat in _PREFERENCE_READ_PATTERNS):
            return MemoryRouteDecision(
                should_read=True,
                categories=["personal_preferences", "saved_notes"],
                continuity_requested=False,
                reason="preference_or_note_cued",
            )

        if has_project_context:
            return MemoryRouteDecision(
                should_read=True,
                categories=["personal_preferences", "research_history", "saved_notes"],
                continuity_requested=False,
                reason="project_context_active",
            )

        return MemoryRouteDecision(
            should_read=False,
            categories=[],
            continuity_requested=False,
            reason="standalone_scientific_query",
        )
