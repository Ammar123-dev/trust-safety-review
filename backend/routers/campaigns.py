from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Campaign, AIAnalysis
from deterministic import run_all_checks
from ai.orchestrator import orchestrate

router = APIRouter()


@router.get("")
def list_campaigns(db: Session = Depends(get_db)):
    campaigns = db.query(Campaign).order_by(Campaign.submitted_at.desc()).all()
    result = []
    for c in campaigns:
        latest = (
            db.query(AIAnalysis)
            .filter(AIAnalysis.campaign_id == c.id)
            .order_by(AIAnalysis.created_at.desc())
            .first()
        )
        det = run_all_checks(c)
        result.append({
            "id": c.id,
            "title": c.title,
            "organizer": c.organizer,
            "category": c.category,
            "goal_amount": c.goal_amount,
            "raised_amount": c.raised_amount,
            "country": c.country,
            "status": c.status,
            "submitted_at": c.submitted_at.isoformat(),
            "risk_score": latest.risk_score if latest else None,
            "recommended_action": latest.recommended_action if latest else None,
            "mocked": latest.mocked if latest else None,
            "det_flags_triggered": det["triggered_count"],
            "det_flags_severity": det["top_severity"],
        })
    return result


@router.get("/{campaign_id}")
def get_campaign(campaign_id: str, db: Session = Depends(get_db)):
    c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Campaign not found")
    latest = (
        db.query(AIAnalysis)
        .filter(AIAnalysis.campaign_id == c.id)
        .order_by(AIAnalysis.created_at.desc())
        .first()
    )
    det_flags = run_all_checks(c)
    return {
        "id": c.id,
        "title": c.title,
        "organizer": c.organizer,
        "category": c.category,
        "goal_amount": c.goal_amount,
        "raised_amount": c.raised_amount,
        "description": c.description,
        "country": c.country,
        "status": c.status,
        "submitted_at": c.submitted_at.isoformat(),
        "media_urls": c.media_urls,
        "organizer_history": c.organizer_history,
        "payout_info": c.payout_info,
        "deterministic_flags": det_flags,   # rules-based, always computed from raw data
        "analysis": _serialize_analysis(latest),
    }


@router.post("/{campaign_id}/analyze")
def analyze_campaign(campaign_id: str, db: Session = Depends(get_db)):
    """
    Run the full AI orchestration pipeline for a campaign and store the result.
    Deterministic rules fire first; AI agents run after; coordinator merges into
    one recommendation. Always mocked unless OPENAI_API_KEY is set.
    """
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    analysis = orchestrate(campaign, db)
    return _serialize_analysis(analysis)


def _serialize_analysis(a: AIAnalysis | None) -> dict | None:
    if not a:
        return None
    return {
        "id": a.id,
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
    }
