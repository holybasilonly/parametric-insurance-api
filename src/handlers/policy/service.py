"""
Policy business logic.
Reads/writes to Aurora PostgreSQL and enqueues blockchain operations to SQS.
"""
import json
import os
import uuid
import boto3
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from shared.db import get_session
from shared.models import Policy, User
from shared.cache import cache_get, cache_set, cache_delete_pattern

_sqs = boto3.client("sqs", region_name=os.environ.get("AWS_REGION", "us-east-1"))
BLOCKCHAIN_OPS_QUEUE_URL = os.environ["BLOCKCHAIN_OPS_QUEUE_URL"]


class PolicyService:

    def create_policy(self, user_sub: str, data: dict) -> dict:
        self._validate_create(data)
        session: Session = next(get_session())

        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        if not user:
            raise ValueError("User not found. Please complete registration first.")
        if not user.wallet_address:
            raise ValueError("Wallet address not set. Please update your profile.")

        policy = Policy(
            id=uuid.uuid4(),
            user_id=user.id,
            holder_address=user.wallet_address,
            product_type=data["productType"],
            trigger_params=data["triggerParams"],
            premium_amount=data["premiumAmount"],
            payout_amount=data["payoutAmount"],
            currency=data.get("currency", "USDC"),
            start_date=datetime.fromisoformat(data["startDate"]),
            end_date=datetime.fromisoformat(data["endDate"]),
            status="draft",
        )
        session.add(policy)
        session.flush()

        # Enqueue blockchain operation
        _sqs.send_message(
            QueueUrl=BLOCKCHAIN_OPS_QUEUE_URL,
            MessageBody=json.dumps({
                "operation":    "createPolicy",
                "policyId":     str(policy.id),
                "holderAddress": user.wallet_address,
                "productType":  data["productType"],
                "triggerParams": data["triggerParams"],
                "premiumAmount": str(data["premiumAmount"]),
                "payoutAmount":  str(data["payoutAmount"]),
                "currency":      data.get("currency", "USDC"),
                "startDate":     data["startDate"],
                "endDate":       data["endDate"],
            }),
            MessageGroupId=str(policy.id),  # for FIFO queues
        )

        cache_delete_pattern(f"policies:{user_sub}:*")
        return self._serialize(policy)

    def list_policies(self, user_sub: str, filters: dict) -> list[dict]:
        cache_key = f"policies:{user_sub}:{json.dumps(filters, sort_keys=True)}"
        cached = cache_get(cache_key)
        if cached is not None:
            return cached

        session: Session = next(get_session())
        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        if not user:
            return []

        query = session.query(Policy).filter_by(user_id=user.id)
        if "status" in filters:
            query = query.filter_by(status=filters["status"])
        if "productType" in filters:
            query = query.filter_by(product_type=filters["productType"])

        policies = query.order_by(Policy.created_at.desc()).all()
        result = [self._serialize(p) for p in policies]
        cache_set(cache_key, result)
        return result

    def get_policy(self, user_sub: str, policy_id: str) -> dict | None:
        cache_key = f"policy:{policy_id}"
        cached = cache_get(cache_key)
        if cached is not None:
            return cached

        session: Session = next(get_session())
        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        policy = session.query(Policy).filter_by(id=policy_id, user_id=user.id if user else None).first()
        if not policy:
            return None

        result = self._serialize(policy)
        cache_set(cache_key, result, ttl=300)
        return result

    def update_policy(self, user_sub: str, policy_id: str, data: dict) -> dict | None:
        session: Session = next(get_session())
        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        policy = session.query(Policy).filter_by(id=policy_id, user_id=user.id if user else None).first()
        if not policy:
            return None
        if policy.status not in ("draft",):
            raise ValueError("Only draft policies can be updated")

        allowed_fields = {"trigger_params", "start_date", "end_date"}
        for field in allowed_fields:
            camel = "".join(w.capitalize() if i else w for i, w in enumerate(field.split("_")))
            if camel in data:
                setattr(policy, field, data[camel])

        cache_delete_pattern(f"policies:{user_sub}:*")
        cache_delete_pattern(f"policy:{policy_id}")
        return self._serialize(policy)

    def cancel_policy(self, user_sub: str, policy_id: str) -> None:
        session: Session = next(get_session())
        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        policy = session.query(Policy).filter_by(id=policy_id, user_id=user.id if user else None).first()
        if not policy:
            raise ValueError("Policy not found")
        if policy.status not in ("draft", "active"):
            raise ValueError(f"Cannot cancel a policy with status '{policy.status}'")

        policy.status = "cancelled"
        cache_delete_pattern(f"policies:{user_sub}:*")
        cache_delete_pattern(f"policy:{policy_id}")

    def _validate_create(self, data: dict) -> None:
        required = ["productType", "triggerParams", "premiumAmount", "payoutAmount", "startDate", "endDate"]
        missing = [f for f in required if f not in data]
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")
        valid_types = {"weather", "flight", "seismic", "crop"}
        if data["productType"] not in valid_types:
            raise ValueError(f"productType must be one of {valid_types}")

    def _serialize(self, policy: Policy) -> dict:
        return {
            "id":            str(policy.id),
            "chainPolicyId": policy.chain_policy_id,
            "productType":   policy.product_type,
            "triggerParams": policy.trigger_params,
            "premiumAmount": str(policy.premium_amount),
            "payoutAmount":  str(policy.payout_amount),
            "currency":      policy.currency,
            "status":        policy.status,
            "startDate":     policy.start_date.isoformat() if policy.start_date else None,
            "endDate":       policy.end_date.isoformat() if policy.end_date else None,
            "createdAt":     policy.created_at.isoformat() if policy.created_at else None,
        }
