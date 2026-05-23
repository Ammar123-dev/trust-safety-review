from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import AIAnalysis, Campaign, Review, ReviewerFeedback

router = APIRouter()


@router.get("/metrics")
def get_metrics(db: Session = Depends(get_db)):
    """
    Aggregate metrics for the evaluation view.

    These numbers are the signal the platform uses to calibrate the AI:
    high override rates flag systematic AI errors; low confidence calibration
    means the model is over- or under-confident relative to human judgment.
    """
    campaigns = db.query(Campaign).all()
    analyses = db.query(AIAnalysis).all()
    reviews = db.query(Review).all()
    feedback = db.query(ReviewerFeedback).all()

    # ── Campaign status counts ─────────────────────────────────────────────
    status_counts: dict[str, int] = {}
    for c in campaigns:
        status_counts[c.status] = status_counts.get(c.status, 0) + 1

    # ── Analysis provider split ────────────────────────────────────────────
    mocked_count = sum(1 for a in analyses if a.mocked)
    live_count = sum(1 for a in analyses if not a.mocked)

    # ── Override rate ──────────────────────────────────────────────────────
    # Reviews where the human decision differs from the AI recommendation.
    reviews_with_ai = [r for r in reviews if r.ai_recommendation]
    overrides = [r for r in reviews_with_ai if r.decision != r.ai_recommendation]
    override_rate = len(overrides) / len(reviews_with_ai) if reviews_with_ai else None

    # ── Agreement rate ─────────────────────────────────────────────────────
    # Drawn from explicit ReviewerFeedback.agreed_with_ai field.
    agreements = [f for f in feedback if f.agreed_with_ai]
    agreement_rate = len(agreements) / len(feedback) if feedback else None

    # ── Recommendation distribution (all analyses, latest per campaign) ────
    # Use all analyses so the chart reflects AI output volume accurately.
    rec_dist: dict[str, int] = {}
    for a in analyses:
        rec_dist[a.recommended_action] = rec_dist.get(a.recommended_action, 0) + 1

    # ── Human decision distribution ────────────────────────────────────────
    dec_dist: dict[str, int] = {}
    for r in reviews:
        dec_dist[r.decision] = dec_dist.get(r.decision, 0) + 1

    # ── Risk score distribution (latest analysis per campaign) ─────────────
    risk_dist = {"low (< 0.4)": 0, "medium (0.4–0.7)": 0, "high (> 0.7)": 0}
    # Take only the most recent analysis per campaign to avoid double-counting.
    latest: dict[str, AIAnalysis] = {}
    for a in sorted(analyses, key=lambda x: x.created_at):
        latest[a.campaign_id] = a
    for a in latest.values():
        if a.risk_score >= 0.7:
            risk_dist["high (> 0.7)"] += 1
        elif a.risk_score >= 0.4:
            risk_dist["medium (0.4–0.7)"] += 1
        else:
            risk_dist["low (< 0.4)"] += 1

    # ── Confidence calibration ─────────────────────────────────────────────
    # For each confidence bin, show how often reviewers agreed with that
    # analysis. Well-calibrated AI: high confidence → high agreement rate.
    feedback_by_analysis: dict[int, ReviewerFeedback] = {f.analysis_id: f for f in feedback}
    bins = [
        ("0.0–0.25", 0.0, 0.25),
        ("0.25–0.5", 0.25, 0.5),
        ("0.5–0.75", 0.5, 0.75),
        ("0.75–1.0", 0.75, 1.01),
    ]
    calibration = []
    for label, lo, hi in bins:
        bin_analyses = [a for a in analyses if lo <= a.confidence < hi]
        if not bin_analyses:
            continue
        reviewed_in_bin = [
            feedback_by_analysis[a.id]
            for a in bin_analyses
            if a.id in feedback_by_analysis
        ]
        calibration.append({
            "bin": label,
            "avg_confidence": round(
                sum(a.confidence for a in bin_analyses) / len(bin_analyses), 3
            ),
            "agreement_rate": (
                round(sum(1 for f in reviewed_in_bin if f.agreed_with_ai) / len(reviewed_in_bin), 3)
                if reviewed_in_bin else None
            ),
            "analyses_count": len(bin_analyses),
            "reviewed_count": len(reviewed_in_bin),
        })

    return {
        "total_campaigns": len(campaigns),
        "status_counts": status_counts,
        "total_analyses": len(analyses),
        "mocked_analyses": mocked_count,
        "live_analyses": live_count,
        "total_reviews": len(reviews),
        "override_count": len(overrides),
        "override_rate": round(override_rate, 3) if override_rate is not None else None,
        "agreement_count": len(agreements),
        "agreement_rate": round(agreement_rate, 3) if agreement_rate is not None else None,
        "avg_ai_confidence": (
            round(sum(a.confidence for a in analyses) / len(analyses), 3) if analyses else None
        ),
        "recommendation_distribution": rec_dist,
        "decision_distribution": dec_dist,
        "risk_score_distribution": risk_dist,
        "confidence_calibration": calibration,
    }
