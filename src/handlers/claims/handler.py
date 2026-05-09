"""
Claims Service Lambda handler.

Routes:
  GET /claims           → list_claims
  GET /claims/{id}      → get_claim
"""
import logging
from shared.auth import get_user_sub_from_event
from shared.response import ok, error, not_found, internal_error
from .service import ClaimsService

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_service = ClaimsService()


def lambda_handler(event: dict, context) -> dict:
    method      = event.get("httpMethod", "")
    path        = event.get("resource", event.get("path", ""))
    path_params = event.get("pathParameters") or {}

    try:
        user_sub = get_user_sub_from_event(event)
    except ValueError as exc:
        return error(str(exc), status=401, code="UNAUTHORIZED")

    try:
        if method == "GET" and path == "/claims":
            qs     = event.get("queryStringParameters") or {}
            result = _service.list_claims(user_sub=user_sub, filters=qs)
            return ok(result)

        if method == "GET" and "/claims/" in path:
            claim_id = path_params.get("id")
            result   = _service.get_claim(user_sub=user_sub, claim_id=claim_id)
            return ok(result) if result else not_found("Claim")

        return error("Route not found", status=404, code="NOT_FOUND")

    except Exception as exc:
        logger.exception("Unhandled error in claims handler")
        return internal_error(exc)
