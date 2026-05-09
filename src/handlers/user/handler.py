"""
User Service Lambda handler.

Routes:
  POST  /users          → register
  GET   /users/me       → get_me
  PATCH /users/me       → update_me
  POST  /users/kyc      → upload_kyc
"""
import json
import logging
from shared.auth import get_user_sub_from_event
from shared.response import ok, error, not_found, internal_error
from .service import UserService

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_service = UserService()


def lambda_handler(event: dict, context) -> dict:
    method = event.get("httpMethod", "")
    path   = event.get("resource", event.get("path", ""))

    try:
        user_sub = get_user_sub_from_event(event)
    except ValueError as exc:
        return error(str(exc), status=401, code="UNAUTHORIZED")

    try:
        if method == "POST" and path == "/users":
            body = json.loads(event.get("body") or "{}")
            result = _service.register(user_sub=user_sub, data=body)
            return ok(result, status=201)

        if method == "GET" and path == "/users/me":
            result = _service.get_me(user_sub=user_sub)
            return ok(result) if result else not_found("User")

        if method == "PATCH" and path == "/users/me":
            body = json.loads(event.get("body") or "{}")
            result = _service.update_me(user_sub=user_sub, data=body)
            return ok(result) if result else not_found("User")

        if method == "POST" and path == "/users/kyc":
            body = json.loads(event.get("body") or "{}")
            result = _service.upload_kyc(user_sub=user_sub, data=body)
            return ok(result)

        return error("Route not found", status=404, code="NOT_FOUND")

    except ValueError as exc:
        return error(str(exc))
    except Exception as exc:
        logger.exception("Unhandled error in user handler")
        return internal_error(exc)
