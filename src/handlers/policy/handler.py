"""
Policy Service Lambda handler.

Routes:
  POST   /policies           → create_policy
  GET    /policies           → list_policies
  GET    /policies/{id}      → get_policy
  PATCH  /policies/{id}      → update_policy
  DELETE /policies/{id}      → cancel_policy
"""
import json
import logging
from shared.auth import get_user_sub_from_event
from shared.response import ok, error, not_found, internal_error
from .service import PolicyService

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_service = PolicyService()

ROUTE_MAP = {
    ("POST",   "/policies"):       "create",
    ("GET",    "/policies"):       "list",
    ("GET",    "/policies/{id}"):  "get",
    ("PATCH",  "/policies/{id}"):  "update",
    ("DELETE", "/policies/{id}"):  "cancel",
}


def lambda_handler(event: dict, context) -> dict:
    method   = event.get("httpMethod", "")
    path     = event.get("resource", event.get("path", ""))
    path_params = event.get("pathParameters") or {}

    try:
        user_sub = get_user_sub_from_event(event)
    except ValueError as exc:
        return error(str(exc), status=401, code="UNAUTHORIZED")

    try:
        action = ROUTE_MAP.get((method, path))

        if action == "create":
            body = json.loads(event.get("body") or "{}")
            result = _service.create_policy(user_sub=user_sub, data=body)
            return ok(result, status=202)

        if action == "list":
            qs = event.get("queryStringParameters") or {}
            result = _service.list_policies(user_sub=user_sub, filters=qs)
            return ok(result)

        if action == "get":
            policy_id = path_params.get("id")
            result = _service.get_policy(user_sub=user_sub, policy_id=policy_id)
            return ok(result) if result else not_found("Policy")

        if action == "update":
            policy_id = path_params.get("id")
            body = json.loads(event.get("body") or "{}")
            result = _service.update_policy(user_sub=user_sub, policy_id=policy_id, data=body)
            return ok(result) if result else not_found("Policy")

        if action == "cancel":
            policy_id = path_params.get("id")
            _service.cancel_policy(user_sub=user_sub, policy_id=policy_id)
            return ok({"message": "Policy cancellation requested"})

        return error(f"Route not found: {method} {path}", status=404, code="NOT_FOUND")

    except PermissionError as exc:
        return error(str(exc), status=403, code="FORBIDDEN")
    except ValueError as exc:
        return error(str(exc), status=400, code="VALIDATION_ERROR")
    except Exception as exc:
        logger.exception("Unhandled error in policy handler")
        return internal_error(exc)
