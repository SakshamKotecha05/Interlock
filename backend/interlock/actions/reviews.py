import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Mapped, Session, mapped_column

from interlock.actions.models import (
    ActionReview,
    ActionReviewStatus,
    ResolveActionReview,
)
from interlock.persistence.database import Base


class ReviewConflictError(Exception):
    pass


class ReviewPermissionError(Exception):
    pass


class ActionReviewRow(Base):
    __tablename__ = "action_reviews"

    review_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    trace_id: Mapped[str] = mapped_column(String(64), index=True)
    action_id: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    required_role: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(24), index=True)
    version: Mapped[int] = mapped_column(Integer)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class ActionReviewStore:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        Base.metadata.create_all(engine)

    def create(self, trace_id: str, action_id: str, required_role: str) -> ActionReview:
        created_at = datetime.now(UTC)
        row = ActionReviewRow(
            review_id=f"review_{uuid4().hex}",
            trace_id=trace_id,
            action_id=action_id,
            required_role=required_role,
            status=ActionReviewStatus.PENDING.value,
            version=1,
            due_at=created_at + timedelta(minutes=15),
            created_at=created_at,
        )
        with Session(self._engine) as session:
            session.add(row)
            session.commit()
            return self._to_domain(row)

    def get(self, review_id: str) -> ActionReview | None:
        with Session(self._engine) as session:
            return self._to_domain(session.get(ActionReviewRow, review_id))

    def resolve(self, review_id: str, request: ResolveActionReview) -> ActionReview | None:
        with Session(self._engine) as session:
            row = session.get(ActionReviewRow, review_id)
            if row is None:
                return None
            current = self._to_domain(row)
            if current.idempotency_key == request.idempotency_key:
                return current
            if row.version != request.expected_version:
                raise ReviewConflictError("Review version conflict")
            if row.status != ActionReviewStatus.PENDING.value:
                raise ReviewConflictError("Review is already resolved")
            if request.reviewer_role != row.required_role:
                raise ReviewPermissionError("Reviewer role is not authorized")
            row.status = request.resolution
            row.version += 1
            row.resolved_at = datetime.now(UTC)
            row.resolution_json = json.dumps(
                {
                    "reviewer_id": request.reviewer_id,
                    "reviewer_role": request.reviewer_role,
                    "reason_code": request.reason_code,
                    "note": request.note,
                    "idempotency_key": request.idempotency_key,
                },
                sort_keys=True,
                separators=(",", ":"),
            )
            session.commit()
            return self._to_domain(row)

    @staticmethod
    def _to_domain(row: ActionReviewRow | None) -> ActionReview | None:
        if row is None:
            return None
        resolution = json.loads(row.resolution_json) if row.resolution_json else {}
        return ActionReview(
            review_id=row.review_id,
            trace_id=row.trace_id,
            action_id=row.action_id,
            required_role=row.required_role,
            status=ActionReviewStatus(row.status),
            version=row.version,
            due_at=row.due_at,
            created_at=row.created_at,
            resolved_at=row.resolved_at,
            **resolution,
        )
