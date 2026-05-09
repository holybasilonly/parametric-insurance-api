"""
Cognito JWT verification for API Gateway Lambda authorizer and handler-level auth checks.
Fetches Cognito public keys (JWKS) and verifies RS256 JWT tokens.
"""
import json
import os
import urllib.request
from functools import lru_cache
from jose import jwt, JWTError


COGNITO_REGION    = os.environ.get("COGNITO_REGION", os.environ.get("AWS_REGION", "us-east-1"))
COGNITO_USER_POOL = os.environ["COGNITO_USER_POOL_ID"]
COGNITO_CLIENT_ID = os.environ["COGNITO_CLIENT_ID"]

JWKS_URL = (
    f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/"
    f"{COGNITO_USER_POOL}/.well-known/jwks.json"
)


@lru_cache(maxsize=1)
def _get_jwks() -> dict:
    with urllib.request.urlopen(JWKS_URL, timeout=5) as resp:
        return json.loads(resp.read())


def verify_token(token: str) -> dict:
    """
    Verify a Cognito JWT access token and return the decoded claims.
    Raises ValueError on any verification failure.
    """
    jwks = _get_jwks()
    try:
        claims = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            audience=COGNITO_CLIENT_ID,
            options={"verify_at_hash": False},
        )
    except JWTError as exc:
        raise ValueError(f"Invalid token: {exc}") from exc

    if claims.get("token_use") != "access":
        raise ValueError("Token is not an access token")

    return claims


def get_user_sub_from_event(event: dict) -> str:
    """
    Extract the Cognito sub (user ID) from the Lambda event's requestContext.
    API Gateway inserts the authorizer context when a Cognito authorizer is configured.
    """
    try:
        return event["requestContext"]["authorizer"]["claims"]["sub"]
    except (KeyError, TypeError) as exc:
        raise ValueError("Could not extract user sub from event context") from exc
