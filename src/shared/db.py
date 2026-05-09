"""
Aurora PostgreSQL connection factory using SQLAlchemy.
Connection string is fetched from AWS Secrets Manager at cold-start.
"""
import json
import os
import boto3
from functools import lru_cache
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base

Base = declarative_base()

_secrets_client = boto3.client("secretsmanager", region_name=os.environ.get("AWS_REGION", "us-east-1"))


@lru_cache(maxsize=1)
def _get_db_credentials() -> dict:
    secret_arn = os.environ["DB_SECRET_ARN"]
    response = _secrets_client.get_secret_value(SecretId=secret_arn)
    return json.loads(response["SecretString"])


def get_engine():
    creds = _get_db_credentials()
    url = (
        f"postgresql+psycopg2://{creds['username']}:{creds['password']}"
        f"@{creds['host']}:{creds.get('port', 5432)}/{creds['dbname']}"
    )
    return create_engine(
        url,
        pool_size=2,          # keep low for Lambda (each instance holds its own pool)
        max_overflow=0,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=None)


def get_session():
    """Yields a SQLAlchemy session, bound to the engine at first call."""
    engine = get_engine()
    SessionLocal.configure(bind=engine)
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def health_check() -> bool:
    """Ping the database. Used by health-check endpoints."""
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
