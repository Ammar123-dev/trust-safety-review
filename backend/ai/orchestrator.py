"""
Orchestration coordinator.

Pipeline per campaign:
  1. Deterministic checks — rules-based, always run, no LLM involved.
  2. Agent calls — each agent has one job; the provider decides mocked vs live.
  3. Coordinator merges agent outputs + det flags into one structured recommendation.
  4. Persist analysis + write audit entry.

The human reviewer then approves, rejects, or overrides. The AI never acts directly.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy.orm import Session

from deterministic import run_all_checks
from models import AIAnalysis, AuditLog

from .agents import (
    run_coordinator,
    run_duplicate_detector,
    run_escalation_advisor,
    run_fraud_analyzer,
    run_policy_classifier,
    run_summarizer,
)
from .provider import get_provider

if TYPE_CHECKING:
    from models import Campaign


def orchestrate(campaign: "Campaign", db: Session) -> AIAnalysis:
    # 1. Deterministic checks — fast, auditable, no API cost.
    det_flags = run_all_checks(campaign)

    # 2. Select provider; run each agent.
    provider = get_provider(campaign.id)

    summarizer_out = run_summarizer(campaign, provider)
    policy_out = run_policy_classifier(campaign, provider)
    duplicate_out = run_duplicate_detector(campaign, provider)
    fraud_out = run_fraud_analyzer(campaign, provider)
    escalation_out = run_escalation_advisor(campaign, provider)

    agent_outputs = {
        "summarizer": summarizer_out.model_dump(),
        "policy_classifier": policy_out.model_dump(),
        "duplicate_detector": duplicate_out.model_dump(),
        "fraud_analyzer": fraud_out.model_dump(),
        "escalation_advisor": escalation_out.model_dump(),
    }

    # 3. Coordinator synthesizes the final recommendation.
    coordinator_out = run_coordinator(campaign, provider, agent_outputs, det_flags)

    # 4. Persist.
    analysis = AIAnalysis(
        campaign_id=campaign.id,
        risk_score=coordinator_out.risk_score,
        risk_factors=[f.model_dump() for f in coordinator_out.risk_factors],
        recommended_action=coordinator_out.recommended_action,
        confidence=coordinator_out.confidence,
        summary=coordinator_out.summary,
        policy_flags=[f.model_dump() for f in coordinator_out.policy_flags],
        duplicate_signals=coordinator_out.duplicate_signals.model_dump(),
        fraud_signals=coordinator_out.fraud_signals,
        mocked=provider.mocked,
        agent_outputs={
            **agent_outputs,
            "deterministic_flags": det_flags,  # kept in agent_outputs for /debug view
        },
    )
    db.add(analysis)
    db.flush()

    db.add(
        AuditLog(
            campaign_id=campaign.id,
            actor="ai",
            action="analysis_complete",
            details={
                "analysis_id": analysis.id,
                "risk_score": analysis.risk_score,
                "recommended_action": analysis.recommended_action,
                "confidence": analysis.confidence,
                "mocked": provider.mocked,
                "det_flags_triggered": det_flags["triggered_count"],
            },
        )
    )
    db.commit()
    db.refresh(analysis)
    return analysis
