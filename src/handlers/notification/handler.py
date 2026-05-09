"""
Notification Service Lambda handler.
Handles both API requests (preference management) and SQS-triggered message delivery.
"""
import json
import logging
from shared.auth import get_user_sub_from_event
from shared.response import ok, error, internal_error
from .service import NotificationService

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_service = NotificationService()


def lambda_handler(event: dict, context) -> dict:
    # SQS trigger — process notification messages from SNS fan-out
    if "Records" in event:
        for record in event["Records"]:
            try:
                body = json.loads(record["body"])
                # SNS wraps the message in a Message field
                message = json.loads(body.get("Message", body))
                _service.process_notification(message)
            except Exception:
                logger.exception("Failed to process notification record")
        return {"statusCode": 200}

    # HTTP request — manage notification preferences
    method = event.get("httpMethod", "")
    path   = event.get("resource", event.get("path", ""))

    try:
        user_sub = get_user_sub_from_event(event)
    except ValueError as exc:
        return error(str(exc), status=401, code="UNAUTHORIZED")

    try:
        if method == "POST" and path == "/notifications/preferences":
            body   = json.loads(event.get("body") or "{}")
            result = _service.update_preferences(user_sub=user_sub, data=body)
            return ok(result)

        if method == "GET" and path == "/notifications/preferences":
            result = _service.get_preferences(user_sub=user_sub)
            return ok(result)

        return error("Route not found", status=404, code="NOT_FOUND")

    except Exception as exc:
        logger.exception("Unhandled error in notification handler")
        return internal_error(exc)
