"""Pydantic schemas for structured agent outputs and the merged coordinator result."""
from typing import Literal
from pydantic import BaseModel, Field


class SummarizerOutput(BaseModel):
    summary: str
    key_claims: list[str]


class PolicyClassifierOutput(BaseModel):
    violations: list[str]
    categories_checked: list[str]


class DuplicateMatch(BaseModel):
    campaign_id: str
    similarity: float
    status: str


class DuplicateDetectorOutput(BaseModel):
    method: str
    candidates_checked: int
    matches: list[DuplicateMatch]


class FraudAnalyzerOutput(BaseModel):
    payout_velocity_ok: bool
    metadata_consistent: bool
    payment_anomalies: list[str]


class EscalationAdvisorOutput(BaseModel):
    escalate: bool
    reason: str


class RiskFactor(BaseModel):
    factor: str
    severity: Literal["high", "medium", "low"]
    explanation: str


class PolicyFlag(BaseModel):
    policy: str
    triggered: bool
    evidence: str


class DuplicateSignals(BaseModel):
    similar_campaigns_found: int
    highest_similarity: float
    explanation: str


class CoordinatorOutput(BaseModel):
    """The merged final recommendation produced by the orchestration coordinator."""
    risk_score: float = Field(ge=0.0, le=1.0)
    risk_factors: list[RiskFactor]
    recommended_action: Literal["approve", "review", "reject", "escalate"]
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    policy_flags: list[PolicyFlag]
    duplicate_signals: DuplicateSignals
    fraud_signals: list[str]
