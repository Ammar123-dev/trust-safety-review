"""
Deterministic fixture data for the FixtureProvider.

Each entry is keyed by campaign_id and returns the exact structured output
a real LLM would return — risk score, factors with explanations, recommended
action, confidence, and per-agent outputs. This lets the system be fully
demoed and evaluated without API cost or network dependency, which is a
standard AI-prototyping pattern used here intentionally.
"""

FIXTURE_ANALYSES: dict[str, dict] = {
    "camp_001": {
        # Verified NGO with clean history — straightforward approval.
        "risk_score": 0.08,
        "risk_factors": [
            {
                "factor": "Established organization",
                "severity": "low",
                "explanation": "Organization registered for 7+ years with verified 501(c)(3) status and three prior successful campaigns.",
            },
            {
                "factor": "Realistic goal amount",
                "severity": "low",
                "explanation": "$45,000 goal is proportionate to the stated infrastructure project scope.",
            },
        ],
        "recommended_action": "approve",
        "confidence": 0.94,
        "summary": (
            "Al-Noor Foundation is a verified NGO with a multi-year track record on this platform. "
            "Campaign goal, media, and payout information are all internally consistent. "
            "No policy violations, duplicate signals, or fraud indicators detected. "
            "Recommend immediate approval."
        ),
        "policy_flags": [],
        "duplicate_signals": {
            "similar_campaigns_found": 0,
            "highest_similarity": 0.0,
            "explanation": "No similar active campaigns detected.",
        },
        "fraud_signals": [],
        "agent_outputs": {
            "summarizer": {
                "summary": "Verified NGO campaign for clean water infrastructure in rural Pakistan.",
                "key_claims": ["501(c)(3) registered", "7-year platform history", "concrete deliverables listed"],
            },
            "policy_classifier": {
                "violations": [],
                "categories_checked": ["prohibited_content", "misleading_claims", "political_content"],
            },
            "duplicate_detector": {
                "method": "title_and_description_hashing",
                "candidates_checked": 3,
                "matches": [],
            },
            "fraud_analyzer": {
                "payout_velocity_ok": True,
                "metadata_consistent": True,
                "payment_anomalies": [],
            },
            "escalation_advisor": {
                "escalate": False,
                "reason": "All signals within normal range for verified NGO.",
            },
        },
    },

    "camp_002": {
        # Suspicious duplicate — copied media, payout doesn't match organizer, prior flag.
        "risk_score": 0.87,
        "risk_factors": [
            {
                "factor": "Duplicate media detected",
                "severity": "high",
                "explanation": "Three images match pixel-for-pixel with campaign camp_legacy_2023_flood, which was previously removed for fraud.",
            },
            {
                "factor": "Payout destination mismatch",
                "severity": "high",
                "explanation": "Bank account country (Nigeria) does not match organizer's stated location (United Kingdom) or beneficiary location (Syria).",
            },
            {
                "factor": "Prior flag on organizer account",
                "severity": "high",
                "explanation": "Organizer account received a fraud flag 14 months ago; campaign was refunded. Pattern matches the current submission.",
            },
            {
                "factor": "Abnormal payout velocity request",
                "severity": "medium",
                "explanation": "Campaign requests immediate payout at $500 raised, well below platform's standard $1,000 threshold for emergency campaigns.",
            },
        ],
        "recommended_action": "reject",
        "confidence": 0.91,
        "summary": (
            "This campaign exhibits multiple high-confidence fraud signals that combine into a clear risk pattern: "
            "reused imagery from a previously removed fraudulent campaign, a three-country payout mismatch, "
            "and an organizer with a prior fraud flag. The early payout velocity request is consistent with "
            "hit-and-run donation fraud. Recommend rejection and account review."
        ),
        "policy_flags": [
            {
                "policy": "duplicate_content",
                "triggered": True,
                "evidence": "Image hash match with removed campaign camp_legacy_2023_flood",
            },
            {
                "policy": "payout_destination_verification",
                "triggered": True,
                "evidence": "Three-jurisdiction mismatch on payout routing",
            },
        ],
        "duplicate_signals": {
            "similar_campaigns_found": 1,
            "highest_similarity": 0.96,
            "explanation": "96% content similarity with camp_legacy_2023_flood (removed for fraud, 2023-11).",
        },
        "fraud_signals": [
            "Reused media from previously removed campaign",
            "Payout bank country mismatch (NG vs UK/SY)",
            "Organizer prior fraud flag (2023)",
            "Below-threshold early payout request",
        ],
        "agent_outputs": {
            "summarizer": {
                "summary": "Emergency relief campaign for Syrian flood victims, submitted by UK-based organizer.",
                "key_claims": ["Urgent need", "Established community ties", "Previous relief work"],
            },
            "policy_classifier": {
                "violations": ["duplicate_content", "payout_destination_verification"],
                "categories_checked": ["prohibited_content", "misleading_claims", "payout_routing"],
            },
            "duplicate_detector": {
                "method": "perceptual_hash_and_text_similarity",
                "candidates_checked": 47,
                "matches": [
                    {"campaign_id": "camp_legacy_2023_flood", "similarity": 0.96, "status": "removed_fraud"}
                ],
            },
            "fraud_analyzer": {
                "payout_velocity_ok": False,
                "metadata_consistent": False,
                "payment_anomalies": [
                    "Payout bank country (NG) != organizer country (UK)",
                    "Payout bank country (NG) != beneficiary country (SY)",
                    "Early payout threshold below platform minimum",
                ],
            },
            "escalation_advisor": {
                "escalate": False,
                "reason": "Sufficient evidence for outright rejection; escalation not needed.",
            },
        },
    },

    "camp_003": {
        # Ambiguous political/humanitarian campaign — medium confidence, needs human judgment.
        "risk_score": 0.48,
        "risk_factors": [
            {
                "factor": "Political content ambiguity",
                "severity": "medium",
                "explanation": "Campaign references an ongoing territorial dispute. Content may be interpreted as political advocacy, which is borderline under platform policy §4.2.",
            },
            {
                "factor": "Unverified organizer",
                "severity": "medium",
                "explanation": "Organizer account is 3 months old with no prior campaigns. Identity not yet verified.",
            },
            {
                "factor": "Credible humanitarian need cited",
                "severity": "low",
                "explanation": "Beneficiary situation corroborated by two linked international news sources. Need appears genuine.",
            },
        ],
        "recommended_action": "escalate",
        "confidence": 0.61,
        "summary": (
            "This campaign sits in a genuinely ambiguous zone: the humanitarian need appears credible "
            "based on external corroboration, but the political framing and unverified organizer create "
            "policy risk that requires human judgment. AI confidence is intentionally low here — "
            "a moderator with regional context should review before any decision."
        ),
        "policy_flags": [
            {
                "policy": "political_content",
                "triggered": True,
                "evidence": "References to territorial dispute in Gaza/West Bank region",
            }
        ],
        "duplicate_signals": {
            "similar_campaigns_found": 2,
            "highest_similarity": 0.41,
            "explanation": "Two thematically similar campaigns active; content similarity below fraud threshold.",
        },
        "fraud_signals": [],
        "agent_outputs": {
            "summarizer": {
                "summary": "Medical supply campaign for families displaced by conflict in the West Bank.",
                "key_claims": ["Medical urgency", "Linked to Al Jazeera and Reuters reports", "Funds to verified hospital"],
            },
            "policy_classifier": {
                "violations": ["political_content_borderline"],
                "categories_checked": ["prohibited_content", "political_content", "misleading_claims"],
            },
            "duplicate_detector": {
                "method": "semantic_similarity",
                "candidates_checked": 12,
                "matches": [
                    {"campaign_id": "camp_089", "similarity": 0.41, "status": "active"},
                    {"campaign_id": "camp_112", "similarity": 0.38, "status": "active"},
                ],
            },
            "fraud_analyzer": {
                "payout_velocity_ok": True,
                "metadata_consistent": True,
                "payment_anomalies": [],
            },
            "escalation_advisor": {
                "escalate": True,
                "reason": "Political content borderline + unverified organizer requires human reviewer with regional policy expertise.",
            },
        },
    },

    "camp_004": {
        # Clear fraud — payment anomalies, conflicting metadata, multiple red flags.
        "risk_score": 0.95,
        "risk_factors": [
            {
                "factor": "Conflicting organizer metadata",
                "severity": "high",
                "explanation": "IP geolocation (Romania) conflicts with stated organizer location (United States). Device fingerprint matches three other flagged accounts.",
            },
            {
                "factor": "Implausible fundraising velocity",
                "severity": "high",
                "explanation": "Campaign raised $12,000 in 4 hours from 11 donors, all accounts created within the past 72 hours — consistent with coordinated self-funding.",
            },
            {
                "factor": "Fabricated beneficiary",
                "severity": "high",
                "explanation": "Named beneficiary hospital cannot be found in any public registry. Address resolves to a vacant lot on Google Maps.",
            },
            {
                "factor": "Payment processor anomaly",
                "severity": "high",
                "explanation": "All 11 donations routed through the same VPN exit node. Transaction pattern consistent with card-testing fraud.",
            },
        ],
        "recommended_action": "reject",
        "confidence": 0.97,
        "summary": (
            "Extremely high confidence fraud. Every major signal is present: device fingerprint linked to known "
            "bad actors, coordinated self-funding pattern, fabricated beneficiary institution, and card-testing "
            "transaction signatures. Recommend immediate rejection, account suspension, and referral to the "
            "payment processor fraud team."
        ),
        "policy_flags": [
            {
                "policy": "coordinated_inauthentic_behavior",
                "triggered": True,
                "evidence": "11 new-account donors from same VPN node within 4 hours",
            },
            {
                "policy": "fabricated_beneficiary",
                "triggered": True,
                "evidence": "Beneficiary hospital not found in any public registry",
            },
        ],
        "duplicate_signals": {
            "similar_campaigns_found": 0,
            "highest_similarity": 0.12,
            "explanation": "No content duplicates; this appears to be a novel fraud attempt.",
        },
        "fraud_signals": [
            "Device fingerprint linked to 3 prior flagged accounts",
            "IP/location mismatch (RO vs US)",
            "11 donations from VPN exit node — card testing pattern",
            "Coordinated self-funding: all donors created <72h ago",
            "Beneficiary institution not verifiable",
        ],
        "agent_outputs": {
            "summarizer": {
                "summary": "Children's cancer treatment fund for St. Raphael's Children's Hospital, Chicago.",
                "key_claims": ["Urgent treatment needed", "Hospital verified", "Matching gift offer"],
            },
            "policy_classifier": {
                "violations": ["coordinated_inauthentic_behavior", "fabricated_beneficiary"],
                "categories_checked": ["prohibited_content", "misleading_claims", "identity_fraud"],
            },
            "duplicate_detector": {
                "method": "title_and_description_hashing",
                "candidates_checked": 5,
                "matches": [],
            },
            "fraud_analyzer": {
                "payout_velocity_ok": False,
                "metadata_consistent": False,
                "payment_anomalies": [
                    "All 11 donations from single VPN exit node",
                    "IP geolocation (RO) != stated location (US)",
                    "Device fingerprint matches accounts: bad_actor_001, bad_actor_007, bad_actor_019",
                    "Donor account age: all created 2025-05-20 to 2025-05-22",
                ],
            },
            "escalation_advisor": {
                "escalate": False,
                "reason": "Evidence is conclusive; payment processor referral more appropriate than internal escalation.",
            },
        },
    },
}
