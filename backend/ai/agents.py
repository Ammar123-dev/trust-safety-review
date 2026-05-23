"""
Individual agent functions — each has a single responsibility and returns a
typed Pydantic model. The provider handles whether the call is mocked or live;
these functions only define what to ask and how to interpret the answer.
"""
from __future__ import annotations

import json
from typing import TYPE_CHECKING

from .schemas import (
    CoordinatorOutput,
    DuplicateDetectorOutput,
    EscalationAdvisorOutput,
    FraudAnalyzerOutput,
    PolicyClassifierOutput,
    SummarizerOutput,
)

if TYPE_CHECKING:
    from models import Campaign
    from .provider import FixtureProvider, OpenAIProvider


def _campaign_json(campaign: "Campaign") -> str:
    return json.dumps(
        {
            "id": campaign.id,
            "title": campaign.title,
            "organizer": campaign.organizer,
            "category": campaign.category,
            "description": campaign.description,
            "goal_amount": campaign.goal_amount,
            "raised_amount": campaign.raised_amount,
            "country": campaign.country,
            "media_urls": campaign.media_urls,
            "organizer_history": campaign.organizer_history,
            "payout_info": campaign.payout_info,
        },
        indent=2,
    )


def run_summarizer(
    campaign: "Campaign",
    provider: "FixtureProvider | OpenAIProvider",
) -> SummarizerOutput:
    return provider.complete(
        agent_name="summarizer",
        system_prompt=(
            "You are a campaign analyst for a crowdfunding Trust & Safety team. "
            "Summarize the campaign and identify its key claims. "
            "Return JSON: {summary: string, key_claims: [string, ...]}"
        ),
        user_message=_campaign_json(campaign),
        response_model=SummarizerOutput,
    )


def run_policy_classifier(
    campaign: "Campaign",
    provider: "FixtureProvider | OpenAIProvider",
) -> PolicyClassifierOutput:
    return provider.complete(
        agent_name="policy_classifier",
        system_prompt=(
            "You are a policy compliance agent for a crowdfunding platform. "
            "Check the campaign against these policy categories: "
            "prohibited_content, misleading_claims, political_content, "
            "payout_routing, identity_fraud, duplicate_content, "
            "coordinated_inauthentic_behavior, fabricated_beneficiary. "
            "Return JSON: {violations: [string, ...], categories_checked: [string, ...]}"
        ),
        user_message=_campaign_json(campaign),
        response_model=PolicyClassifierOutput,
    )


def run_duplicate_detector(
    campaign: "Campaign",
    provider: "FixtureProvider | OpenAIProvider",
) -> DuplicateDetectorOutput:
    return provider.complete(
        agent_name="duplicate_detector",
        system_prompt=(
            "You are a duplicate detection agent. Analyze the campaign for signs it "
            "reuses content from other campaigns via perceptual hashing, text similarity, "
            "or semantic matching. "
            "Return JSON: {method: string, candidates_checked: int, "
            "matches: [{campaign_id: string, similarity: float, status: string}]}"
        ),
        user_message=_campaign_json(campaign),
        response_model=DuplicateDetectorOutput,
    )


def run_fraud_analyzer(
    campaign: "Campaign",
    provider: "FixtureProvider | OpenAIProvider",
) -> FraudAnalyzerOutput:
    return provider.complete(
        agent_name="fraud_analyzer",
        system_prompt=(
            "You are a fraud detection agent. Analyze payout information and campaign "
            "metadata for consistency, location mismatches, payout velocity anomalies, "
            "and coordinated transaction patterns. "
            "Return JSON: {payout_velocity_ok: bool, metadata_consistent: bool, "
            "payment_anomalies: [string, ...]}"
        ),
        user_message=_campaign_json(campaign),
        response_model=FraudAnalyzerOutput,
    )


def run_escalation_advisor(
    campaign: "Campaign",
    provider: "FixtureProvider | OpenAIProvider",
) -> EscalationAdvisorOutput:
    return provider.complete(
        agent_name="escalation_advisor",
        system_prompt=(
            "You are an escalation advisor for a Trust & Safety review team. "
            "Determine whether this campaign requires escalation to a senior human reviewer "
            "due to ambiguity, political sensitivity, or insufficient evidence for a clear decision. "
            "Return JSON: {escalate: bool, reason: string}"
        ),
        user_message=_campaign_json(campaign),
        response_model=EscalationAdvisorOutput,
    )


def run_coordinator(
    campaign: "Campaign",
    provider: "FixtureProvider | OpenAIProvider",
    agent_outputs: dict,
    det_flags: dict,
) -> CoordinatorOutput:
    """
    Synthesizes all agent outputs and deterministic flags into one final recommendation.
    AI recommends only — it never takes irreversible action. The human reviewer decides.
    """
    context = json.dumps(
        {
            "campaign_id": campaign.id,
            "deterministic_flags": det_flags,
            "agent_outputs": agent_outputs,
        },
        indent=2,
    )
    return provider.complete(
        agent_name="coordinator",
        system_prompt=(
            "You are the risk coordinator for a crowdfunding Trust & Safety system. "
            "Given deterministic rule results and per-agent analysis, produce a merged risk assessment. "
            "IMPORTANT: You only recommend — a human reviewer makes the final decision. "
            "Return JSON: {"
            "risk_score: float 0-1, "
            "risk_factors: [{factor: str, severity: high|medium|low, explanation: str}], "
            "recommended_action: approve|review|reject|escalate, "
            "confidence: float 0-1, "
            "summary: str, "
            "policy_flags: [{policy: str, triggered: bool, evidence: str}], "
            "duplicate_signals: {similar_campaigns_found: int, highest_similarity: float, explanation: str}, "
            "fraud_signals: [str]"
            "}"
        ),
        user_message=context,
        response_model=CoordinatorOutput,
    )
