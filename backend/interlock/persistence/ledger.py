import hashlib
import json
from datetime import UTC, datetime

from sqlalchemy import DateTime, Integer, String, Text, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Mapped, Session, mapped_column

from interlock.domain.assessment import Assessment
from interlock.domain.ledger import LedgerEvent
from interlock.persistence.database import Base


class LedgerEventRow(Base):
    __tablename__ = "ledger_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trace_id: Mapped[str] = mapped_column(String(64), index=True)
    event_type: Mapped[str] = mapped_column(String(80))
    payload_json: Mapped[str] = mapped_column(Text)
    previous_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    event_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LedgerRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        Base.metadata.create_all(engine)

    def append(self, trace_id: str, event_type: str, payload: dict) -> LedgerEvent:
        created_at = datetime.now(UTC)
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))

        with Session(self._engine) as session:
            previous_hash = session.scalar(
                select(LedgerEventRow.event_hash)
                .where(LedgerEventRow.trace_id == trace_id)
                .order_by(LedgerEventRow.id.desc())
                .limit(1)
            )
            event_hash = self._calculate_hash(
                trace_id=trace_id,
                event_type=event_type,
                payload_json=payload_json,
                previous_hash=previous_hash,
                created_at=created_at,
            )
            row = LedgerEventRow(
                trace_id=trace_id,
                event_type=event_type,
                payload_json=payload_json,
                previous_hash=previous_hash,
                event_hash=event_hash,
                created_at=created_at,
            )
            session.add(row)
            session.commit()
            return self._to_domain(row)

    def events_for_trace(self, trace_id: str) -> list[LedgerEvent]:
        with Session(self._engine) as session:
            rows = session.scalars(
                select(LedgerEventRow)
                .where(LedgerEventRow.trace_id == trace_id)
                .order_by(LedgerEventRow.id)
            ).all()
            return [self._to_domain(row) for row in rows]

    def assessments(self) -> list[Assessment]:
        with Session(self._engine) as session:
            rows = session.scalars(
                select(LedgerEventRow)
                .where(LedgerEventRow.event_type == "assessment.completed")
                .order_by(LedgerEventRow.id)
            ).all()
            return [Assessment.model_validate(json.loads(row.payload_json)) for row in rows]

    def verify_trace(self, trace_id: str) -> bool:
        events = self.events_for_trace(trace_id)
        previous_hash: str | None = None
        for event in events:
            payload_json = json.dumps(event.payload, sort_keys=True, separators=(",", ":"))
            expected_hash = self._calculate_hash(
                trace_id=event.trace_id,
                event_type=event.event_type,
                payload_json=payload_json,
                previous_hash=previous_hash,
                created_at=event.created_at,
            )
            if event.previous_hash != previous_hash or event.event_hash != expected_hash:
                return False
            previous_hash = event.event_hash
        return bool(events)

    @staticmethod
    def _calculate_hash(
        *,
        trace_id: str,
        event_type: str,
        payload_json: str,
        previous_hash: str | None,
        created_at: datetime,
    ) -> str:
        canonical_timestamp = (
            created_at.replace(tzinfo=UTC)
            if created_at.tzinfo is None
            else created_at.astimezone(UTC)
        ).isoformat()
        canonical_event = "|".join(
            [trace_id, event_type, payload_json, previous_hash or "", canonical_timestamp]
        )
        return hashlib.sha256(canonical_event.encode()).hexdigest()

    @staticmethod
    def _to_domain(row: LedgerEventRow) -> LedgerEvent:
        return LedgerEvent(
            trace_id=row.trace_id,
            event_type=row.event_type,
            payload=json.loads(row.payload_json),
            previous_hash=row.previous_hash,
            event_hash=row.event_hash,
            created_at=row.created_at,
        )
