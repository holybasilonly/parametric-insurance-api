"""
SQLAlchemy ORM models mirroring the Aurora PostgreSQL schema.
All financial amounts stored as Numeric(36, 18) to handle ERC-20 token precision.
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Numeric, DateTime, Boolean,
    ForeignKey, JSON, Integer, Text, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from .db import Base


def _now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cognito_sub     = Column(String(128), unique=True, nullable=False, index=True)
    email           = Column(String(255), unique=True, nullable=False)
    wallet_address  = Column(String(42), unique=True, nullable=True)
    kyc_status      = Column(String(20), default="pending")   # pending|approved|rejected
    kyc_document_s3 = Column(String(512), nullable=True)
    created_at      = Column(DateTime(timezone=True), default=_now)
    updated_at      = Column(DateTime(timezone=True), default=_now, onupdate=_now)

    policies = relationship("Policy", back_populates="user")


class Policy(Base):
    __tablename__ = "policies"
    __table_args__ = (
        Index("ix_policies_holder_status", "holder_address", "status"),
    )

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id         = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    chain_policy_id = Column(String(66), unique=True, nullable=True)   # on-chain tx hash
    holder_address  = Column(String(42), nullable=False)
    product_type    = Column(String(50), nullable=False)               # weather|flight|seismic|crop
    trigger_params  = Column(JSON, nullable=False)                      # {"operator": "GTE", "threshold": 120}
    premium_amount  = Column(Numeric(36, 18), nullable=False)
    payout_amount   = Column(Numeric(36, 18), nullable=False)
    currency        = Column(String(10), default="USDC")
    token_address   = Column(String(42), nullable=True)
    status          = Column(String(20), default="draft")
    # status: draft | pending_chain | active | claimed | expired | cancelled
    start_date      = Column(DateTime(timezone=True), nullable=True)
    end_date        = Column(DateTime(timezone=True), nullable=True)
    policy_document_s3 = Column(String(512), nullable=True)
    created_at      = Column(DateTime(timezone=True), default=_now)
    updated_at      = Column(DateTime(timezone=True), default=_now, onupdate=_now)

    user     = relationship("User", back_populates="policies")
    payments = relationship("Payment", back_populates="policy")
    claims   = relationship("Claim", back_populates="policy")


class Payment(Base):
    __tablename__ = "payments"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    policy_id       = Column(UUID(as_uuid=True), ForeignKey("policies.id"), nullable=False)
    amount          = Column(Numeric(36, 18), nullable=False)
    currency        = Column(String(10), default="USDC")
    tx_hash         = Column(String(66), unique=True, nullable=True)
    status          = Column(String(20), default="pending")   # pending|confirmed|failed
    created_at      = Column(DateTime(timezone=True), default=_now)
    updated_at      = Column(DateTime(timezone=True), default=_now, onupdate=_now)

    policy = relationship("Policy", back_populates="payments")


class Claim(Base):
    __tablename__ = "claims"
    __table_args__ = (
        Index("ix_claims_policy_status", "policy_id", "status"),
    )

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    policy_id       = Column(UUID(as_uuid=True), ForeignKey("policies.id"), nullable=False)
    chain_claim_id  = Column(String(66), nullable=True)
    trigger_value   = Column(Numeric(36, 6), nullable=True)    # observed value that triggered
    trigger_params  = Column(JSON, nullable=True)               # trigger definition snapshot
    payout_amount   = Column(Numeric(36, 18), nullable=True)
    payout_tx_hash  = Column(String(66), nullable=True)
    status          = Column(String(20), default="triggered")  # triggered|paid|failed
    triggered_at    = Column(DateTime(timezone=True), nullable=True)
    created_at      = Column(DateTime(timezone=True), default=_now)

    policy = relationship("Policy", back_populates="claims")


class BlockchainEvent(Base):
    """Raw on-chain events as indexed by the Indexer service."""
    __tablename__ = "blockchain_events"
    __table_args__ = (
        Index("ix_blockchain_events_policy_event", "chain_policy_id", "event_name"),
    )

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chain_policy_id = Column(String(66), nullable=True, index=True)
    tx_hash         = Column(String(66), nullable=False, index=True)
    block_number    = Column(Integer, nullable=False)
    event_name      = Column(String(100), nullable=False)
    event_data      = Column(JSON, nullable=False)
    indexed_at      = Column(DateTime(timezone=True), default=_now)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id         = Column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    email_enabled   = Column(Boolean, default=True)
    push_enabled    = Column(Boolean, default=True)
    push_token      = Column(String(512), nullable=True)    # FCM device token
    created_at      = Column(DateTime(timezone=True), default=_now)
    updated_at      = Column(DateTime(timezone=True), default=_now, onupdate=_now)
