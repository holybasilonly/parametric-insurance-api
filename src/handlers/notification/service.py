"""
Notification business logic.
Sends emails via SES and push notifications via FCM.
"""
import os
import boto3
import logging
from sqlalchemy.orm import Session
from shared.db import get_session
from shared.models import User, NotificationPreference

logger = logging.getLogger(__name__)

_ses = boto3.client("ses", region_name=os.environ.get("AWS_REGION", "us-east-1"))
FROM_EMAIL = os.environ.get("FROM_EMAIL", "noreply@parametricinsurance.example.com")


class NotificationService:

    def process_notification(self, message: dict) -> None:
        """
        Process an event message from SNS and route to email/push channels.
        message example: { "eventType": "PolicyConfirmed", "userId": "...", "policyId": "...", ... }
        """
        event_type = message.get("eventType")
        user_id    = message.get("userId")
        if not user_id:
            return

        session: Session = next(get_session())
        prefs = session.query(NotificationPreference).filter_by(user_id=user_id).first()
        user  = session.query(User).filter_by(id=user_id).first()
        if not user or not prefs:
            return

        subject, body = self._compose_message(event_type, message)
        if not subject:
            logger.warning("Unknown event type for notification: %s", event_type)
            return

        if prefs.email_enabled and user.email:
            self._send_email(user.email, subject, body)

        if prefs.push_enabled and prefs.push_token:
            self._send_push(prefs.push_token, subject, body)

    def update_preferences(self, user_sub: str, data: dict) -> dict:
        session: Session = next(get_session())
        user = session.query(User).filter_by(cognito_sub=user_sub).first()
        if not user:
            raise ValueError("User not found")

        prefs = session.query(NotificationPreference).filter_by(user_id=user.id).first()
        if not prefs:
            raise ValueError("Notification preferences not found")

        if "emailEnabled" in data:
            prefs.email_enabled = bool(data["emailEnabled"])
        if "pushEnabled" in data:
            prefs.push_enabled = bool(data["pushEnabled"])
        if "pushToken" in data:
            prefs.push_token = data["pushToken"]

        return self._serialize(prefs)

    def get_preferences(self, user_sub: str) -> dict:
        session: Session = next(get_session())
        user  = session.query(User).filter_by(cognito_sub=user_sub).first()
        prefs = session.query(NotificationPreference).filter_by(user_id=user.id if user else None).first()
        return self._serialize(prefs) if prefs else {}

    def _send_email(self, to: str, subject: str, body: str) -> None:
        try:
            _ses.send_email(
                Source=FROM_EMAIL,
                Destination={"ToAddresses": [to]},
                Message={
                    "Subject": {"Data": subject},
                    "Body":    {"Text": {"Data": body}},
                },
            )
        except Exception:
            logger.exception("Failed to send email to %s", to)

    def _send_push(self, token: str, title: str, body: str) -> None:
        # Placeholder: integrate with FCM via HTTP v1 API or via SNS Mobile Push
        logger.info("Push notification queued for token %s: %s", token[:8], title)

    def _compose_message(self, event_type: str, message: dict) -> tuple[str, str]:
        templates = {
            "PolicyConfirmed": (
                "Your policy is active",
                f"Your parametric insurance policy {message.get('policyId', '')} is now active on-chain.",
            ),
            "ClaimTriggered": (
                "Payout triggered for your policy",
                f"A parametric trigger was met for policy {message.get('policyId', '')}. "
                f"Payout of {message.get('payoutAmount', '')} USDC has been sent to your wallet.",
            ),
            "PolicyCancelled": (
                "Policy cancelled",
                f"Your policy {message.get('policyId', '')} has been cancelled.",
            ),
        }
        return templates.get(event_type, ("", ""))

    def _serialize(self, prefs: NotificationPreference) -> dict:
        return {
            "emailEnabled": prefs.email_enabled,
            "pushEnabled":  prefs.push_enabled,
            "hasPushToken": bool(prefs.push_token),
        }
