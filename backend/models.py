from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text, JSON
)
from sqlalchemy.orm import relationship
from database import Base


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    organizer = Column(String, nullable=False)
    category = Column(String, nullable=False)
    goal_amount = Column(Float, nullable=False)
    raised_amount = Column(Float, default=0.0)
    description = Column(Text, nullable=False)
    country = Column(String, nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="pending")  # pending | approved | rejected | escalated
    media_urls = Column(JSON, default=list)
    organizer_history = Column(JSON, default=dict)  # prior campaigns, flags, etc.
    payout_info = Column(JSON, default=dict)

    analyses = relationship("AIAnalysis", back_populates="campaign")
    reviews = relationship("Review", back_populates="campaign")
    audit_logs = relationship("AuditLog", back_populates="campaign")


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    campaign_id = Column(String, ForeignKey("campaigns.id"), nullable=False)
    risk_score = Column(Float, nullable=False)           # 0.0–1.0
    risk_factors = Column(JSON, default=list)            # [{ factor, severity, explanation }]
    recommended_action = Column(String, nullable=False)  # approve | review | reject | escalate
    confidence = Column(Float, nullable=False)           # 0.0–1.0
    summary = Column(Text)
    policy_flags = Column(JSON, default=list)
    duplicate_signals = Column(JSON, default=dict)
    fraud_signals = Column(JSON, default=list)
    mocked = Column(Boolean, default=True)              # True = FixtureProvider, False = live LLM
    agent_outputs = Column(JSON, default=dict)          # raw per-agent results for /debug
    created_at = Column(DateTime, default=datetime.utcnow)

    campaign = relationship("Campaign", back_populates="analyses")
    feedback = relationship("ReviewerFeedback", back_populates="analysis")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, autoincrement=True)
    campaign_id = Column(String, ForeignKey("campaigns.id"), nullable=False)
    reviewer_id = Column(String, nullable=False)
    decision = Column(String, nullable=False)   # approve | reject | escalate
    notes = Column(Text)
    override_reason = Column(Text)              # populated when reviewer disagrees with AI rec
    ai_recommendation = Column(String)          # what AI said at time of review
    created_at = Column(DateTime, default=datetime.utcnow)

    campaign = relationship("Campaign", back_populates="reviews")
    feedback = relationship("ReviewerFeedback", back_populates="review", uselist=False)


class ReviewerFeedback(Base):
    """Structured capture of whether the reviewer agreed with the AI analysis."""
    __tablename__ = "reviewer_feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    review_id = Column(Integer, ForeignKey("reviews.id"), nullable=False)
    analysis_id = Column(Integer, ForeignKey("ai_analyses.id"), nullable=False)
    agreed_with_ai = Column(Boolean, nullable=False)
    disagreement_reasons = Column(JSON, default=list)  # which risk factors were wrong/missing
    created_at = Column(DateTime, default=datetime.utcnow)

    review = relationship("Review", back_populates="feedback")
    analysis = relationship("AIAnalysis", back_populates="feedback")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    campaign_id = Column(String, ForeignKey("campaigns.id"), nullable=False)
    actor = Column(String, nullable=False)       # "system", "ai", or reviewer id
    action = Column(String, nullable=False)
    details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    campaign = relationship("Campaign", back_populates="audit_logs")
