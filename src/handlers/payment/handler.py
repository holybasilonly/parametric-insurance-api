"""
Payment Service Lambda handler.

Routes:
  POST /payments           → initiate_payment
  GET  /payments/{id}      → get_payment
"""
import json
import logging
from shared.auth import get_user_sub_from_event
from shared.response import ok, error, not_found, internal_error
from .service import PaymentService

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_service = PaymentService()


def lambda_handler(event: dict, context) -> dict:
    method   = event.get("httpMethod", "")
    path     = event.get("resource", event.get("path", ""))
    path_params = event.get("pathParameters") or {}

    try:
        user_sub = get_user_sub_from_event(event)
    except ValueError as exc:
        return error(str(exc), status=401, code="UNAUTHORIZED")

    try:
        if method == "POST" and path == "/payments":
            body = json.loads(event.get("body") or "{}")
            result = _service.initiate_payment(user_sub=user_sub, data=body)
            return ok(result, status=202)

        if method == "GET" and "/payments/" in path:
            payment_id = path_params.get("id")
            result = _service.get_payment(user_sub=user_sub, payment_id=payment_id)
            return ok(result) if result else not_found("Payment")

        return error("Route not found", status=404, code="NOT_FOUND")

    except ValueError as exc:
        return error(str(exc))
    except Exception as exc:
        logger.exception("Unhandled error in payment handler")
        return internal_error(exc)
