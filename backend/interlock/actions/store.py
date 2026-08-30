import json

from sqlalchemy import String, Text, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Mapped, Session, mapped_column

from interlock.actions.models import PersistedAction
from interlock.persistence.database import Base


class ActionRecordRow(Base):
    __tablename__ = "action_records"

    trace_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    action_id: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    state: Mapped[str] = mapped_column(String(32), index=True)
    record_json: Mapped[str] = mapped_column(Text)


class ActionStore:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        Base.metadata.create_all(engine)

    @property
    def engine(self) -> Engine:
        return self._engine

    def save(self, action: PersistedAction) -> None:
        payload = action.model_dump_json()
        with Session(self._engine) as session:
            row = session.get(ActionRecordRow, action.assessment.trace_id)
            if row is None:
                row = ActionRecordRow(
                    trace_id=action.assessment.trace_id,
                    action_id=action.proposal.action_id,
                    idempotency_key=action.proposal.idempotency_key,
                    state=action.assessment.state.value,
                    record_json=payload,
                )
                session.add(row)
            else:
                row.state = action.assessment.state.value
                row.record_json = payload
            session.commit()

    def get_by_trace(self, trace_id: str) -> PersistedAction | None:
        with Session(self._engine) as session:
            row = session.get(ActionRecordRow, trace_id)
            return self._to_domain(row)

    def get_by_action(self, action_id: str) -> PersistedAction | None:
        with Session(self._engine) as session:
            row = session.scalar(
                select(ActionRecordRow).where(ActionRecordRow.action_id == action_id)
            )
            return self._to_domain(row)

    def get_by_idempotency_key(self, idempotency_key: str) -> PersistedAction | None:
        with Session(self._engine) as session:
            row = session.scalar(
                select(ActionRecordRow).where(
                    ActionRecordRow.idempotency_key == idempotency_key
                )
            )
            return self._to_domain(row)

    @staticmethod
    def _to_domain(row: ActionRecordRow | None) -> PersistedAction | None:
        if row is None:
            return None
        return PersistedAction.model_validate(json.loads(row.record_json))
