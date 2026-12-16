from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from app.models.common import StrictModel, utc_now

PolicyStage = Literal["input", "dialog", "retrieval", "execution", "ingestion", "output"]
PolicyAction = Literal["allow", "mask", "quarantine", "block", "review"]
RiskLevel = Literal["low", "medium", "high", "critical"]


class SecurityPolicyDecision(StrictModel):
    """Structured security policy decision emitted across all Phase 2 enforcement layers."""

    policy_id: str = Field(min_length=1)
    stage: PolicyStage
    action: PolicyAction
    reason_code: str = Field(min_length=1)
    risk_level: RiskLevel = "low"
    policy_version: str = "2.0.0"
    latency_ms: float = 0.0
    audit_metadata: dict[str, Any] = Field(default_factory=dict)
    decided_at: datetime = Field(default_factory=utc_now)

    @property
    def blocked(self) -> bool:
        return self.action in {"block", "quarantine"}
