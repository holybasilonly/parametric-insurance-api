"""
Standard API Gateway Lambda response helpers.
"""
import json
from decimal import Decimal
from datetime import datetime, date


class _Encoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        return super().default(obj)


def ok(body: dict | list, status: int = 200) -> dict:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body, cls=_Encoder),
    }


def error(message: str, status: int = 400, code: str = "BAD_REQUEST") -> dict:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps({"error": {"code": code, "message": message}}),
    }


def not_found(resource: str = "Resource") -> dict:
    return error(f"{resource} not found", status=404, code="NOT_FOUND")


def unauthorized() -> dict:
    return error("Unauthorized", status=401, code="UNAUTHORIZED")


def internal_error(exc: Exception | None = None) -> dict:
    msg = str(exc) if exc else "Internal server error"
    return error(msg, status=500, code="INTERNAL_ERROR")
