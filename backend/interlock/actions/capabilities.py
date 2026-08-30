import base64
import hashlib
import hmac
import json
import os
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from pydantic import BaseModel
from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Mapped, Session, mapped_column

from interlock.actions.models import PersistedAction
from interlock.persistence.database import Base


class CapabilityError(Exception):
    pass


class CapabilityClaims(BaseModel):
    capability_id: str
    nonce: str
    tenant_id: str
    application_id: str
    actor_id: str
    action_id: str
    action_digest: str
    audience: str
    scopes: list[str]
    issued_at: datetime
    expires_at: datetime


class CapabilityNonceRow(Base):
    __tablename__ = "action_capability_nonces"

    nonce: Mapped[str] = mapped_column(String(64), primary_key=True)
    capability_id: Mapped[str] = mapped_column(String(64), unique=True)
    action_id: Mapped[str] = mapped_column(String(80), index=True)
    action_digest: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    consumed: Mapped[bool] = mapped_column(Boolean, default=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CapabilityService:
    def __init__(self, engine: Engine, secret: str | None = None) -> None:
        self._engine = engine
        configured_secret = secret or os.getenv("INTERLOCK_CAPABILITY_SECRET")
        self._secret = configured_secret.encode() if configured_secret else secrets.token_bytes(32)
        Base.metadata.create_all(engine)

    def issue(self, action: PersistedAction) -> str:
        issued_at = datetime.now(UTC)
        claims = CapabilityClaims(
            capability_id=f"cap_{uuid4().hex}",
            nonce=uuid4().hex,
            tenant_id=action.context.tenant_id,
            application_id=action.proposal.application_id,
            actor_id=action.proposal.actor_id,
            action_id=action.proposal.action_id,
            action_digest=action.assessment.action_digest,
            audience="interlock-sandbox-execution-broker",
            scopes=action.registration.required_scopes,
            issued_at=issued_at,
            expires_at=issued_at + timedelta(minutes=5),
        )
        payload = claims.model_dump_json().encode()
        encoded_payload = _base64url_encode(payload)
        signature = hmac.new(self._secret, encoded_payload.encode(), hashlib.sha256).digest()
        token = f"{encoded_payload}.{_base64url_encode(signature)}"
        with Session(self._engine) as session:
            session.add(
                CapabilityNonceRow(
                    nonce=claims.nonce,
                    capability_id=claims.capability_id,
                    action_id=claims.action_id,
                    action_digest=claims.action_digest,
                    expires_at=claims.expires_at,
                )
            )
            session.commit()
        return token

    def verify(self, token: str) -> CapabilityClaims:
        try:
            payload_part, signature_part = token.split(".", maxsplit=1)
            supplied_signature = _base64url_decode(signature_part)
            expected_signature = hmac.new(
                self._secret,
                payload_part.encode(),
                hashlib.sha256,
            ).digest()
            if not hmac.compare_digest(supplied_signature, expected_signature):
                raise CapabilityError("Capability signature is invalid")
            claims = CapabilityClaims.model_validate_json(_base64url_decode(payload_part))
        except CapabilityError:
            raise
        except (ValueError, json.JSONDecodeError) as error:
            raise CapabilityError("Capability is malformed") from error

        expires_at = claims.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= datetime.now(UTC):
            raise CapabilityError("Capability has expired")
        if claims.audience != "interlock-sandbox-execution-broker":
            raise CapabilityError("Capability audience is invalid")
        return claims


def _base64url_encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def _base64url_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
