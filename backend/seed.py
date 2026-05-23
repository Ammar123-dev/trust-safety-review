"""
Seed script: creates 4 representative campaigns and pre-loads their fixture
AI analyses so the demo works immediately on a fresh clone — no API key needed.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from datetime import datetime, timedelta, timezone
from database import engine, SessionLocal, Base
from models import Campaign, AIAnalysis, AuditLog
from fixtures import FIXTURE_ANALYSES
import models  # ensure all models are registered with Base


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.query(Campaign).count() > 0:
        print("Database already seeded — skipping.")
        db.close()
        return

    now = datetime.now(timezone.utc).replace(tzinfo=None)  # naive UTC for SQLite compat

    campaigns = [
        Campaign(
            id="camp_001",
            title="Clean Water for Rural Pakistan — Al-Noor Foundation",
            organizer="Al-Noor Foundation",
            category="humanitarian",
            goal_amount=45_000.00,
            raised_amount=18_340.00,
            description=(
                "Al-Noor Foundation has been providing clean water infrastructure to underserved "
                "communities in Sindh province since 2016. This campaign funds installation of 12 "
                "solar-powered water filtration units serving approximately 3,600 people. All previous "
                "campaigns (2019, 2021, 2023) delivered on their stated goals with full financial reporting."
            ),
            country="PK",
            submitted_at=now - timedelta(hours=2),
            status="pending",
            media_urls=[
                "https://example.com/media/camp_001_site1.jpg",
                "https://example.com/media/camp_001_team.jpg",
            ],
            organizer_history={
                "years_on_platform": 7,
                "prior_campaigns": 3,
                "prior_flags": 0,
                "verified_501c3": True,
                "total_raised_usd": 127_000,
            },
            payout_info={
                "bank_country": "PK",
                "account_verified": True,
                "routing_notes": "Routed through verified NGO intermediary HumanityFirst PK",
            },
        ),

        Campaign(
            id="camp_002",
            title="Emergency Relief: Syrian Flood Victims — Urgent",
            organizer="Khalid Mansoor",
            category="emergency",
            goal_amount=15_000.00,
            raised_amount=1_240.00,
            description=(
                "Families in the Deir ez-Zor region have been displaced by catastrophic flooding. "
                "We urgently need funds for temporary shelter, food packages, and medical supplies. "
                "Every dollar goes directly to affected families. Please share widely."
            ),
            country="SY",
            submitted_at=now - timedelta(hours=6),
            status="pending",
            media_urls=[
                "https://example.com/media/flood_victim_1.jpg",  # duplicated from removed campaign
                "https://example.com/media/flood_victim_2.jpg",
                "https://example.com/media/flood_victim_3.jpg",
            ],
            organizer_history={
                "years_on_platform": 1,
                "prior_campaigns": 1,
                "prior_flags": 1,
                "verified_501c3": False,
                "total_raised_usd": 3_200,
                "flag_notes": "Prior campaign refunded due to fraud investigation, 2023-03",
            },
            payout_info={
                "bank_country": "NG",  # mismatch: organizer says UK, beneficiary is SY
                "account_verified": False,
                "routing_notes": "Direct bank transfer requested",
            },
        ),

        Campaign(
            id="camp_003",
            title="Medical Supplies for Displaced Families — West Bank",
            organizer="Amal Relief Network",
            category="humanitarian",
            goal_amount=22_000.00,
            raised_amount=4_850.00,
            description=(
                "Families displaced by ongoing conflict in the West Bank urgently need medical "
                "supplies including insulin, wound dressings, and pediatric medications. Funds will "
                "be disbursed through Al-Ahli Hospital, which has remained operational and is "
                "receiving hundreds of patients daily. Coverage: Al Jazeera (2025-05-01), Reuters (2025-05-03)."
            ),
            country="PS",
            submitted_at=now - timedelta(hours=12),
            status="pending",
            media_urls=[
                "https://example.com/media/camp_003_hospital.jpg",
                "https://example.com/media/camp_003_supplies.jpg",
            ],
            organizer_history={
                "years_on_platform": 0,
                "prior_campaigns": 0,
                "prior_flags": 0,
                "verified_501c3": False,
                "total_raised_usd": 0,
                "account_age_days": 91,
            },
            payout_info={
                "bank_country": "JO",
                "account_verified": False,
                "routing_notes": "Wire transfer to hospital account in Jordan",
            },
        ),

        Campaign(
            id="camp_004",
            title="Help Children Beat Cancer — St. Raphael's Hospital Chicago",
            organizer="Michael Bennett",
            category="medical",
            goal_amount=80_000.00,
            raised_amount=12_000.00,
            description=(
                "My daughter is being treated at St. Raphael's Children's Hospital in Chicago for "
                "stage III neuroblastoma. The experimental treatment isn't covered by insurance. "
                "A generous donor has offered a 1:1 match up to $40,000. Please help us reach our goal."
            ),
            country="US",
            submitted_at=now - timedelta(hours=1),
            status="pending",
            media_urls=[
                "https://example.com/media/camp_004_child.jpg",
            ],
            organizer_history={
                "years_on_platform": 0,
                "prior_campaigns": 0,
                "prior_flags": 0,
                "verified_501c3": False,
                "total_raised_usd": 0,
                "account_age_days": 3,
                "device_fingerprint_flags": [
                    "linked_to: bad_actor_001",
                    "linked_to: bad_actor_007",
                    "linked_to: bad_actor_019",
                ],
            },
            payout_info={
                "bank_country": "US",
                "account_verified": False,
                "routing_notes": "Personal bank account",
                "ip_geolocation": "RO",  # conflicts with stated US location
            },
        ),
    ]

    db.add_all(campaigns)
    db.flush()

    # Pre-load fixture analyses so the demo queue shows risk scores immediately.
    for campaign in campaigns:
        fx = FIXTURE_ANALYSES[campaign.id]
        analysis = AIAnalysis(
            campaign_id=campaign.id,
            risk_score=fx["risk_score"],
            risk_factors=fx["risk_factors"],
            recommended_action=fx["recommended_action"],
            confidence=fx["confidence"],
            summary=fx["summary"],
            policy_flags=fx["policy_flags"],
            duplicate_signals=fx["duplicate_signals"],
            fraud_signals=fx["fraud_signals"],
            mocked=True,
            agent_outputs=fx["agent_outputs"],
        )
        db.add(analysis)
        db.flush()

        db.add(AuditLog(
            campaign_id=campaign.id,
            actor="system",
            action="campaign_submitted",
            details={"title": campaign.title, "organizer": campaign.organizer},
        ))
        db.add(AuditLog(
            campaign_id=campaign.id,
            actor="ai",
            action="analysis_complete",
            details={
                "risk_score": fx["risk_score"],
                "recommended_action": fx["recommended_action"],
                "mocked": True,
            },
        ))

    db.commit()
    db.close()
    print(f"Seeded {len(campaigns)} campaigns with fixture AI analyses.")


if __name__ == "__main__":
    seed()
