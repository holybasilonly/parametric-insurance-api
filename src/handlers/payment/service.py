"""
Payment business logic.
Validates the premium amount and enqueues a blockchain depositPremium operation.
"""
import json
import os
import uuid
import boto3
from sqlalchemy.orm import Session
from shared.db import get_session
from shared.models import Payment, Policy, User

_sqs = boto3.client("sqs", region_name=os.environ.get("AWS_REGION", "us-east-1"))
BLOCKCHAIN_OPS_QUEUE_URL = os.environ["BLOCKCHAIN_OPS_QUEUE_URL"]


class PaymentService:

    def initiate_payment(self, user_sub: str, data: dict) -> dict:
        required = ["policyId", "amount", "currency"]
        missing = [f for f in required if f not in data]
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")

        session: Session = next(get_session())
        user   = session.query(User).filter_by(cognito_sub=user_sub).first()
        policy = session.query(Policy).filter_by(id=data["policyId"], user_id=user.id if user else None).first()
        if not policy:
            raise ValueError("Policy not found")
        if policy.status != "draft":
            raise ValueError("Policy is not awaiting payment")

        payment = Payment(
            id=uuid.uuid4(),
            policy_id=policy.id,
            amount=data["amount"],
            currency=data.get("currency", "USDC"),
            status="pending",
        )
        session.add(payment)
        session.flush()

        _sqs.send_message(
            QueueUrl=BLOCKCHAIN_OPS_QUEUE_URL,
            MessageBody=json.dumps({
                "operation":  "depositPremium",
                "paymentId":  str(payment.id),
                "policyId":   str(policy.id),
                "holderAddress": user.wallet_address,
                "amount":     str(data["amount"]),
                "currency":   data.get("currency", "USDC"),
            }),
        )

        return self._serialize(payment)

    def get_payment(self, user_sub: str, payment_id: str) -> dict | None:
        session: Session = next(get_session())
        user    = session.query(User).filter_by(cognito_sub=user_sub).first()
        payment = session.query(Payment).filter_by(id=payment_id).first()
        if not payment:
            return None
        policy = session.query(Policy).filter_by(id=payment.policy_id, user_id=user.id if user else None).first()
        if not policy:
            return None
        return self._serialize(payment)

    def _serialize(self, payment: Payment) -> dict:
        return {
            "id":        str(payment.id),
            "policyId":  str(payment.policy_id),
            "amount":    str(payment.amount),
            "currency":  payment.currency,
            "txHash":    payment.tx_hash,
            "status":    payment.status,
            "createdAt": payment.created_at.isoformat() if payment.created_at else None,
        }
