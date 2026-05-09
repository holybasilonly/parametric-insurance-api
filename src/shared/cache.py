"""
Redis client wrapper using redis-py.
Endpoint fetched from Secrets Manager at cold-start.
"""
import json
import os
import boto3
from functools import lru_cache
import redis


_secrets_client = boto3.client("secretsmanager", region_name=os.environ.get("AWS_REGION", "us-east-1"))


@lru_cache(maxsize=1)
def _get_redis_config() -> dict:
    secret_arn = os.environ["REDIS_SECRET_ARN"]
    response = _secrets_client.get_secret_value(SecretId=secret_arn)
    return json.loads(response["SecretString"])


@lru_cache(maxsize=1)
def get_redis() -> redis.Redis:
    config = _get_redis_config()
    return redis.Redis(
        host=config["host"],
        port=int(config.get("port", 6379)),
        password=config.get("password"),
        ssl=True,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )


DEFAULT_TTL = int(os.environ.get("CACHE_TTL_SECONDS", "1800"))


def cache_get(key: str):
    try:
        value = get_redis().get(key)
        return json.loads(value) if value else None
    except Exception:
        return None


def cache_set(key: str, value, ttl: int = DEFAULT_TTL) -> bool:
    try:
        get_redis().setex(key, ttl, json.dumps(value, default=str))
        return True
    except Exception:
        return False


def cache_delete(key: str) -> bool:
    try:
        get_redis().delete(key)
        return True
    except Exception:
        return False


def cache_delete_pattern(pattern: str) -> int:
    """Delete all keys matching a pattern. Use sparingly."""
    try:
        r = get_redis()
        keys = r.keys(pattern)
        if keys:
            r.delete(*keys)
        return len(keys)
    except Exception:
        return 0
