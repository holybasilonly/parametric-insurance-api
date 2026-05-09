"""
User business logic.
"""
import os
import uuid
import boto3
from sqlalchemy.orm import Session
from shared.db import get_session
from shared.models import User, NotificationPreference

_s3 = boto3.client("s3", region_name=os.environ.get("AWS_REGION", "us-east-1"))
KYC_BUCKET = os.environ.get("KYC_BUCKET_NAME", "")


class UserService:

    def register(self, user_sub: str, data: dict) -> dict:
        required = ["email"]
        missing = [f for f in required if f not in data]
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")

        session: Session = next(get_session())
        existing = session.query(User).filter_by(cognito_sub=user_sub).first()
        if existing:
            raise ValueError("User already registered")

        user = User(
            id=uuid.uuid4(),
            cognito_sub=user_sub,
            email=data["email"],
            wallet_address=data.get("walletAddress"),
            kyc_status="pending",
        )
        session.add(user)

        prefs = NotificationPreference(user_id=user.id)
        session.add(prefs)
        return self._serialize(user)

    def get_me(self, user_sub: str) -> dict | None:
        session: Session = next(get_session())
        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        return self._serialize(user) if user else None

    def update_me(self, user_sub: str, data: dict) -> dict | None:
        session: Session = next(get_session())
        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        if not user:
            return None
        if "walletAddress" in data:
            user.wallet_address = data["walletAddress"]
        return self._serialize(user)

    def upload_kyc(self, user_sub: str, data: dict) -> dict:
        """Generates a pre-signed S3 URL for the client to upload KYC document directly."""
        session: Session = next(get_session())
        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        if not user:
            raise ValueError("User not found")

        s3_key = f"kyc/{str(user.id)}/{data.get('filename', 'document.pdf')}"
        presigned_url = _s3.generate_presigned_url(
            "put_object",
            Params={"Bucket": KYC_BUCKET, "Key": s3_key, "ContentType": data.get("contentType", "application/pdf")},
            ExpiresIn=900,
        )
        user.kyc_document_s3 = s3_key
        user.kyc_status = "pending"
        return {"uploadUrl": presigned_url, "s3Key": s3_key}

    def _serialize(self, user: User) -> dict:
        return {
            "id":            str(user.id),
            "email":         user.email,
            "walletAddress": user.wallet_address,
            "kycStatus":     user.kyc_status,
            "createdAt":     user.created_at.isoformat() if user.created_at else None,
        }
