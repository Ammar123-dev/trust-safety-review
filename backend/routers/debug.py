"""
Debug endpoint — returns raw DB state for every table, including full agent
outputs and orchestration traces. Intended for evaluation and development only.

In production this route must be protected (auth middleware, IP allowlist, or
removed entirely) since it exposes internal model state and reviewer PII.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import AIAnalysis, AuditLog, Campaign, Review, ReviewerFeedback

router = APIRouter()


def _campaign_dict(c: Campaign) -> dict:
    return {
        "id": c.id,
        "title": c.title,
        "organizer": c.organizer,
        "category": c.category,
        "goal_amount": c.goal_amount,
        "raised_amount": c.raised_amount,
        "country": c.country,
        "status": c.status,
        "submitted_at": c.submitted_at.isoformat(),
        "media_urls": c.media_urls,
        "organizer_history": c.organizer_history,
        "payout_info": c.payout_info,
    }


def _analysis_dict(a: AIAnalysis) -> dict:
    return {
        "id": a.id,
        "campaign_id": a.campaign_id,
        "risk_score": a.risk_score,
        "risk_factors": a.risk_factors,
        "recommended_action": a.recommended_action,
        "confidence": a.confidence,
        "summary": a.summary,
        "policy_flags": a.policy_flags,
        "duplicate_signals": a.duplicate_signals,
        "fraud_signals": a.fraud_signals,
        "mocked": a.mocked,
        "created_at": a.created_at.isoformat(),
        # Full per-agent outputs + deterministic flags stored here:
        "agent_outputs": a.agent_outputs,
    }


@router.get("/full")
def debug_full(db: Session = Depends(get_db)):
    campaigns = db.query(Campaign).order_by(Campaign.submitted_at.desc()).all()
    analyses = db.query(AIAnalysis).order_by(AIAnalysis.created_at.desc()).all()
    reviews = db.query(Review).order_by(Review.created_at.desc()).all()
    feedback = db.query(ReviewerFeedback).order_by(ReviewerFeedback.created_at.desc()).all()
    audit = db.query(AuditLog).order_by(AuditLog.created_at.desc()).all()

    # Index analyses by campaign for the per-campaign view.
    analyses_by_campaign: dict[str, list] = {}
    for a in analyses:
        analyses_by_campaign.setdefault(a.campaign_id, []).append(_analysis_dict(a))

    reviews_by_campaign: dict[str, list] = {}
    for r in reviews:
        reviews_by_campaign.setdefault(r.campaign_id, []).append({
            "id": r.id,
            "reviewer_id": r.reviewer_id,
            "decision": r.decision,
            "ai_recommendation": r.ai_recommendation,
            "notes": r.notes,
            "override_reason": r.override_reason,
            "created_at": r.created_at.isoformat(),
        })

    feedback_by_review: dict[int, dict] = {}
    for f in feedback:
        feedback_by_review[f.review_id] = {
            "id": f.id,
            "analysis_id": f.analysis_id,
            "agreed_with_ai": f.agreed_with_ai,
            "disagreement_reasons": f.disagreement_reasons,
            "created_at": f.created_at.isoformat(),
        }

    audit_by_campaign: dict[str, list] = {}
    for entry in audit:
        audit_by_campaign.setdefault(entry.campaign_id, []).append({
            "id": entry.id,
            "actor": entry.actor,
            "action": entry.action,
            "details": entry.details,
            "created_at": entry.created_at.isoformat(),
        })

    # Attach reviewer feedback into the review records.
    for cid, campaign_reviews in reviews_by_campaign.items():
        for r in campaign_reviews:
            r["feedback"] = feedback_by_review.get(r["id"])

    # Extract duplicate similarity scores surface-level for quick inspection.
    dup_scores = []
    for a in analyses:
        dup = a.duplicate_signals or {}
        if dup.get("similar_campaigns_found", 0) > 0:
            dup_scores.append({
                "analysis_id": a.id,
                "campaign_id": a.campaign_id,
                "similar_campaigns_found": dup.get("similar_campaigns_found"),
                "highest_similarity": dup.get("highest_similarity"),
                "explanation": dup.get("explanation"),
                "matches": (a.agent_outputs or {})
                    .get("duplicate_detector", {})
                    .get("matches", []),
            })

    campaigns_payload = []
    for c in campaigns:
        campaigns_payload.append({
            "campaign": _campaign_dict(c),
            "analyses": analyses_by_campaign.get(c.id, []),
            "reviews": reviews_by_campaign.get(c.id, []),
            "audit_trace": list(reversed(audit_by_campaign.get(c.id, []))),
        })

    return {
        "_note": (
            "Debug endpoint — not in main nav. "
            "Must be protected in production (auth/IP allowlist)."
        ),
        "system": {
            "table_counts": {
                "campaigns": len(campaigns),
                "analyses": len(analyses),
                "reviews": len(reviews),
                "reviewer_feedback": len(feedback),
                "audit_logs": len(audit),
            },
        },
        "duplicate_similarity_scores": dup_scores,
        "campaigns": campaigns_payload,
    }
