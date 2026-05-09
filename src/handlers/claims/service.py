"""
Claims business logic — reads from indexed PostgreSQL data (no direct blockchain calls).
"""
from sqlalchemy.orm import Session
from shared.db import get_session
from shared.models import Claim, Policy, User
from shared.cache import cache_get, cache_set


class ClaimsService:

    def list_claims(self, user_sub: str, filters: dict) -> list[dict]:
        session: Session = next(get_session())
        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        if not user:
            return []

        query = (
            session.query(Claim)
            .join(Policy, Claim.policy_id == Policy.id)
            .filter(Policy.user_id == user.id)
        )
        if "status" in filters:
            query = query.filter(Claim.status == filters["status"])
        if "policyId" in filters:
            query = query.filter(Claim.policy_id == filters["policyId"])

        return [self._serialize(c) for c in query.order_by(Claim.triggered_at.desc()).all()]

    def get_claim(self, user_sub: str, claim_id: str) -> dict | None:
        cache_key = f"claim:{claim_id}"
        cached = cache_get(cache_key)
        if cached:
            return cached

        session: Session = next(get_session())
        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        claim = (
            session.query(Claim)
            .join(Policy, Claim.policy_id == Policy.id)
            .filter(Claim.id == claim_id, Policy.user_id == (user.id if user else None))
            .first()
        )
        if not claim:
            return None

        result = self._serialize(claim)
        cache_set(cache_key, result, ttl=60)
        return result

    def _serialize(self, claim: Claim) -> dict:
        return {
            "id":            str(claim.id),
            "policyId":      str(claim.policy_id),
            "chainClaimId":  claim.chain_claim_id,
            "triggerValue":  str(claim.trigger_value) if claim.trigger_value else None,
            "triggerParams": claim.trigger_params,
            "payoutAmount":  str(claim.payout_amount) if claim.payout_amount else None,
            "payoutTxHash":  claim.payout_tx_hash,
            "status":        claim.status,
            "triggeredAt":   claim.triggered_at.isoformat() if claim.triggered_at else None,
        }
