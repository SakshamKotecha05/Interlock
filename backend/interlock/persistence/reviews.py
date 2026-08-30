import json
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import DateTime, String, Text, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Mapped, Session, mapped_column

from interlock.domain.assessment import Assessment, Finding, PolicyId
from interlock.domain.review import ReviewResolution, ReviewStatus, ReviewTask
from interlock.persistence.database import Base


class ReviewTaskRow(Base):
    __tablename__ = "review_tasks"

    review_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    trace_id: Mapped[str] = mapped_column(String(64), index=True)
    policy_id: Mapped[str] = mapped_column(String(64))
    protected_output: Mapped[str] = mapped_column(Text)
    findings_json: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reviewer_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)


class ReviewRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        Base.metadata.create_all(engine)

    def create_for_assessment(self, assessment: Assessment) -> ReviewTask:
        review_id = f"review_{uuid4().hex}"
        created_at = datetime.now(UTC)
        row = ReviewTaskRow(
            review_id=review_id,
            trace_id=assessment.trace_id,
            policy_id=assessment.policy_id.value,
            protected_output=assessment.protected_output,
            findings_json=json.dumps(
                [finding.model_dump(mode="json") for finding in assessment.findings],
                sort_keys=True,
                separators=(",", ":"),
            ),
            status=ReviewStatus.PENDING.value,
            created_at=created_at,
        )
        with Session(self._engine) as session:
            session.add(row)
            session.commit()
            return self._to_domain(row)

    def list(self, status: ReviewStatus | None = None) -> list[ReviewTask]:
        with Session(self._engine) as session:
            query = select(ReviewTaskRow).order_by(ReviewTaskRow.created_at.desc())
            if status:
                query = query.where(ReviewTaskRow.status == status.value)
            return [self._to_domain(row) for row in session.scalars(query).all()]

    def resolve(self, review_id: str, resolution: ReviewResolution) -> ReviewTask | None:
        with Session(self._engine) as session:
            row = session.get(ReviewTaskRow, review_id)
            if row is None:
                return None
            if row.status != ReviewStatus.PENDING.value:
                return self._to_domain(row)
            row.status = resolution.resolution.value
            row.reviewer_id = resolution.reviewer_id
            row.note = resolution.note
            session.commit()
            return self._to_domain(row)

    @staticmethod
    def _to_domain(row: ReviewTaskRow) -> ReviewTask:
        return ReviewTask(
            review_id=row.review_id,
            trace_id=row.trace_id,
            policy_id=PolicyId(row.policy_id),
            protected_output=row.protected_output,
            findings=[Finding.model_validate(item) for item in json.loads(row.findings_json)],
            status=ReviewStatus(row.status),
            created_at=row.created_at,
            reviewer_id=row.reviewer_id,
            note=row.note,
        )
