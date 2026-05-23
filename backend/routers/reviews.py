from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from database import get_db
from models import Review, ReviewerFeedback, AIAnalysis, Campaign, AuditLog

router = APIRouter()


class ReviewRequest(BaseModel):
    reviewer_id: str
    decision: str          # approve | reject | escalate
    notes: Optional[str] = None
    override_reason: Optional[str] = None
    agreed_with_ai: Optional[bool] = None
    disagreement_reasons: Optional[list[str]] = None


@router.post("/{campaign_id}")
def submit_review(campaign_id: str, body: ReviewRequest, db: Session = Depends(get_db)):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if body.decision not in ("approve", "reject", "escalate"):
        raise HTTPException(status_code=422, detail="decision must be approve | reject | escalate")

    latest_analysis = (
        db.query(AIAnalysis)
        .filter(AIAnalysis.campaign_id == campaign_id)
        .order_by(AIAnalysis.created_at.desc())
        .first()
    )

    review = Review(
        campaign_id=campaign_id,
        reviewer_id=body.reviewer_id,
        decision=body.decision,
        notes=body.notes,
        override_reason=body.override_reason,
        ai_recommendation=latest_analysis.recommended_action if latest_analysis else None,
    )
    db.add(review)
    db.flush()

    if latest_analysis and body.agreed_with_ai is not None:
        feedback = ReviewerFeedback(
            review_id=review.id,
            analysis_id=latest_analysis.id,
            agreed_with_ai=body.agreed_with_ai,
            disagreement_reasons=body.disagreement_reasons or [],
        )
        db.add(feedback)

    campaign.status = body.decision + "d" if body.decision != "escalate" else "escalated"
    if campaign.status == "rejectd":  # fix English
        campaign.status = "rejected"

    db.add(AuditLog(
        campaign_id=campaign_id,
        actor=body.reviewer_id,
        action=f"review_{body.decision}",
        details={
            "decision": body.decision,
            "ai_recommendation": review.ai_recommendation,
            "agreed_with_ai": body.agreed_with_ai,
            "override_reason": body.override_reason,
            "notes": body.notes,
        },
    ))

    db.commit()
    return {"status": "ok", "review_id": review.id, "campaign_status": campaign.status}
