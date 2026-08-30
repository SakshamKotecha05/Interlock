import hashlib
import json
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import DateTime, String, Text, select, update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Mapped, Session, mapped_column

from interlock.actions.canonicalization import action_digest
from interlock.actions.capabilities import (
    CapabilityError,
    CapabilityNonceRow,
    CapabilityService,
)
from interlock.actions.models import (
    ActionState,
    ExecuteActionRequest,
    ExecutionReceipt,
    PersistedAction,
)
from interlock.actions.store import ActionRecordRow
from interlock.persistence.database import Base
from interlock.sandbox.tools import execute_registered_sandbox_action


class ExecutionDeniedError(Exception):
    pass


class ExecutionConflictError(Exception):
    pass


class ExecutionReceiptRow(Base):
    __tablename__ = "execution_receipts"

    execution_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    action_id: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    receipt_json: Mapped[str] = mapped_column(Text)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ExecutionBroker:
    def __init__(self, engine: Engine, capability_service: CapabilityService) -> None:
        self._engine = engine
        self._capabilities = capability_service
        Base.metadata.create_all(engine)

    def execute(
        self,
        action: PersistedAction,
        request: ExecuteActionRequest,
    ) -> ExecutionReceipt:
        try:
            claims = self._capabilities.verify(request.capability)
        except CapabilityError as error:
            raise ExecutionDeniedError(str(error)) from error
        if claims.action_id != action.proposal.action_id:
            raise ExecutionDeniedError("Capability is bound to a different action")
        proposed_at_execution = action.proposal.model_copy(
            update={"parameters": request.parameters}
        )
        supplied_digest = action_digest(proposed_at_execution, action.context)
        if supplied_digest != claims.action_digest:
            raise ExecutionDeniedError("Action parameters do not match the capability")
        with Session(self._engine) as session:
            existing_row = session.scalar(
                select(ExecutionReceiptRow).where(
                    ExecutionReceiptRow.action_id == action.proposal.action_id
                )
            )
            if existing_row is not None:
                existing_receipt = ExecutionReceipt.model_validate_json(
                    existing_row.receipt_json
                )
                if existing_receipt.idempotency_key == request.idempotency_key:
                    return existing_receipt
                raise ExecutionConflictError("Capability has already been consumed")
        started_at = datetime.now(UTC)
        with Session(self._engine) as session:
            nonce = session.get(CapabilityNonceRow, claims.nonce)
            if nonce is None:
                raise ExecutionDeniedError("Capability nonce is not recognized")
            if (
                nonce.capability_id != claims.capability_id
                or nonce.action_id != claims.action_id
                or nonce.action_digest != claims.action_digest
            ):
                raise ExecutionDeniedError("Capability does not match its persisted nonce")
            persisted_expiry = nonce.expires_at
            if persisted_expiry.tzinfo is None:
                persisted_expiry = persisted_expiry.replace(tzinfo=UTC)
            if persisted_expiry <= started_at:
                raise ExecutionDeniedError("Capability nonce has expired")
            if nonce.consumed:
                existing_row = session.scalar(
                    select(ExecutionReceiptRow).where(
                        ExecutionReceiptRow.action_id == action.proposal.action_id
                    )
                )
                if existing_row is not None:
                    existing_receipt = ExecutionReceipt.model_validate_json(
                        existing_row.receipt_json
                    )
                    if existing_receipt.idempotency_key == request.idempotency_key:
                        return existing_receipt
                raise ExecutionConflictError("Capability has already been consumed")
        if action.assessment.state is not ActionState.CAPABILITY_ISSUED:
            raise ExecutionDeniedError("Action is not authorized for execution")
        with Session(self._engine) as session:
            claimed = session.execute(
                update(CapabilityNonceRow)
                .where(
                    CapabilityNonceRow.nonce == claims.nonce,
                    CapabilityNonceRow.capability_id == claims.capability_id,
                    CapabilityNonceRow.action_id == claims.action_id,
                    CapabilityNonceRow.action_digest == claims.action_digest,
                    CapabilityNonceRow.expires_at > started_at,
                    CapabilityNonceRow.consumed.is_(False),
                )
                .values(consumed=True, consumed_at=started_at)
            )
            session.commit()
            if claimed.rowcount != 1:
                raise ExecutionConflictError("Capability has already been consumed")
        with Session(self._engine) as session:
            acknowledgement = execute_registered_sandbox_action(action)
            completed_at = datetime.now(UTC)
            receipt = ExecutionReceipt(
                execution_id=f"exec_{uuid4().hex}",
                action_id=action.proposal.action_id,
                capability_id=claims.capability_id,
                tool_id=action.proposal.tool_id,
                target_resource=action.proposal.target_resource,
                started_at=started_at,
                completed_at=completed_at,
                status="executed",
                idempotency_key=request.idempotency_key,
                result_digest=hashlib.sha256(
                    json.dumps(
                        acknowledgement,
                        sort_keys=True,
                        separators=(",", ":"),
                    ).encode()
                ).hexdigest(),
                connector_acknowledgement=acknowledgement,
            )
            session.add(
                ExecutionReceiptRow(
                    execution_id=receipt.execution_id,
                    action_id=receipt.action_id,
                    receipt_json=receipt.model_dump_json(),
                    completed_at=completed_at,
                )
            )
            action.assessment.state = ActionState.EXECUTED
            action.assessment.dispatched = True
            row = session.get(ActionRecordRow, action.assessment.trace_id)
            if row is None:
                raise ExecutionDeniedError("Persisted action is missing")
            row.state = action.assessment.state.value
            row.record_json = action.model_dump_json()
            session.commit()
            return receipt
