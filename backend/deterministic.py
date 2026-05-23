"""
Deterministic rules engine.

These checks run independently of any AI model and are evaluated from raw
campaign data alone. They catch the clearest fraud signals — exact duplicates,
known-bad accounts, payout anomalies — without needing LLM reasoning. Keeping
this layer separate from AI makes the system auditable and testable in isolation.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models import Campaign


# ── Static reference data ──────────────────────────────────────────────────────
# In production these would be maintained in the database or a managed service.

# Media URLs/hashes known to belong to removed fraudulent campaigns.
_KNOWN_FRAUD_MEDIA: set[str] = {
    "https://example.com/media/flood_victim_1.jpg",
    "https://example.com/media/flood_victim_2.jpg",
    "https://example.com/media/flood_victim_3.jpg",
}

# Known bad-actor organizer identifiers (account IDs, email hashes, etc.)
_BLACKLISTED_ORGANIZERS: set[str] = {
    "bad_actor_001",
    "bad_actor_007",
    "bad_actor_019",
}

# Minimum raised amount (USD) before an unverified account may request payout.
_PAYOUT_THRESHOLD_USD = 1_000.0

# Countries where a payout bank country mismatch is automatically flagged.
# Mismatch = bank_country ∉ {organizer_country, beneficiary_country (campaign.country)}.
_HIGH_RISK_PAYOUT_COUNTRIES: set[str] = {"NG", "RO", "MM", "KP"}


@dataclass
class FlagResult:
    rule: str
    triggered: bool
    severity: str          # "high" | "medium" | "low" | "info"
    explanation: str
    evidence: dict = field(default_factory=dict)


def check_media_duplicate(campaign: "Campaign") -> FlagResult:
    """Exact match against known-fraud media URLs (hash-based in production)."""
    matched = [url for url in (campaign.media_urls or []) if url in _KNOWN_FRAUD_MEDIA]
    if matched:
        return FlagResult(
            rule="exact_media_duplicate",
            triggered=True,
            severity="high",
            explanation=(
                f"{len(matched)} media asset(s) match pixel-exact content from previously "
                "removed fraudulent campaigns."
            ),
            evidence={"matched_urls": matched},
        )
    return FlagResult(
        rule="exact_media_duplicate",
        triggered=False,
        severity="info",
        explanation="No exact media matches against known-fraud asset library.",
        evidence={"checked": len(campaign.media_urls or [])},
    )


def check_prior_flags(campaign: "Campaign") -> FlagResult:
    """Prior fraud flags on the organizer account or linked device fingerprints."""
    history = campaign.organizer_history or {}
    prior_flags: int = history.get("prior_flags", 0)
    device_flags: list[str] = history.get("device_fingerprint_flags", [])

    # Device fingerprint may link to any known bad-actor account.
    linked_bad_actors = [
        f for f in device_flags
        for bad in _BLACKLISTED_ORGANIZERS
        if bad in f
    ]

    if prior_flags > 0 or linked_bad_actors:
        severity = "high" if linked_bad_actors else "medium"
        parts = []
        if prior_flags:
            notes = history.get("flag_notes", "")
            parts.append(f"{prior_flags} prior flag(s) on account" + (f" — {notes}" if notes else ""))
        if linked_bad_actors:
            parts.append(f"Device fingerprint linked to known bad actors: {', '.join(linked_bad_actors)}")
        return FlagResult(
            rule="prior_flags",
            triggered=True,
            severity=severity,
            explanation=" | ".join(parts),
            evidence={"prior_flags": prior_flags, "linked_bad_actors": linked_bad_actors},
        )
    return FlagResult(
        rule="prior_flags",
        triggered=False,
        severity="info",
        explanation="No prior flags or suspicious device fingerprints on this account.",
        evidence={"prior_flags": 0},
    )


def check_payout_velocity(campaign: "Campaign") -> FlagResult:
    """Flag unverified accounts requesting early payout below platform threshold."""
    payout = campaign.payout_info or {}
    account_verified: bool = payout.get("account_verified", False)
    raised: float = campaign.raised_amount or 0.0

    if not account_verified and raised > 0 and raised < _PAYOUT_THRESHOLD_USD:
        return FlagResult(
            rule="payout_velocity",
            triggered=True,
            severity="medium",
            explanation=(
                f"Unverified payout account requesting disbursement at ${raised:,.0f} raised — "
                f"below platform minimum of ${_PAYOUT_THRESHOLD_USD:,.0f} for unverified accounts."
            ),
            evidence={
                "raised_amount": raised,
                "threshold": _PAYOUT_THRESHOLD_USD,
                "account_verified": False,
            },
        )
    return FlagResult(
        rule="payout_velocity",
        triggered=False,
        severity="info",
        explanation=(
            "Account verified." if account_verified
            else f"Raised ${raised:,.0f} — above payout threshold or no payout requested yet."
        ),
        evidence={"raised_amount": raised, "account_verified": account_verified},
    )


def check_payout_country_mismatch(campaign: "Campaign") -> FlagResult:
    """Flag when the payout bank country is high-risk and doesn't match organizer or beneficiary."""
    payout = campaign.payout_info or {}
    bank_country: str = payout.get("bank_country", "").upper()
    beneficiary_country: str = (campaign.country or "").upper()
    # IP geolocation as additional signal (stored on payout_info for camp_004).
    ip_country: str = payout.get("ip_geolocation", "").upper()

    mismatch_reason = []
    if bank_country in _HIGH_RISK_PAYOUT_COUNTRIES and bank_country != beneficiary_country:
        mismatch_reason.append(
            f"Payout bank country ({bank_country}) is high-risk and does not match "
            f"beneficiary country ({beneficiary_country})"
        )
    if ip_country and ip_country != beneficiary_country and ip_country in _HIGH_RISK_PAYOUT_COUNTRIES:
        mismatch_reason.append(
            f"IP geolocation ({ip_country}) does not match stated location ({beneficiary_country})"
        )

    if mismatch_reason:
        return FlagResult(
            rule="payout_country_mismatch",
            triggered=True,
            severity="high",
            explanation=" | ".join(mismatch_reason),
            evidence={
                "bank_country": bank_country,
                "beneficiary_country": beneficiary_country,
                "ip_geolocation": ip_country or None,
            },
        )
    return FlagResult(
        rule="payout_country_mismatch",
        triggered=False,
        severity="info",
        explanation="Payout country consistent with campaign location.",
        evidence={"bank_country": bank_country, "beneficiary_country": beneficiary_country},
    )


def run_all_checks(campaign: "Campaign") -> dict:
    """Run all deterministic rules and return a structured summary."""
    results = [
        check_media_duplicate(campaign),
        check_prior_flags(campaign),
        check_payout_velocity(campaign),
        check_payout_country_mismatch(campaign),
    ]
    triggered = [r for r in results if r.triggered]
    severity_rank = {"high": 3, "medium": 2, "low": 1, "info": 0}
    top_severity = max((severity_rank[r.severity] for r in triggered), default=0)
    severity_label = {3: "high", 2: "medium", 1: "low", 0: "none"}[top_severity]

    return {
        "triggered_count": len(triggered),
        "top_severity": severity_label,
        "flags": [
            {
                "rule": r.rule,
                "triggered": r.triggered,
                "severity": r.severity,
                "explanation": r.explanation,
                "evidence": r.evidence,
            }
            for r in results
        ],
    }
