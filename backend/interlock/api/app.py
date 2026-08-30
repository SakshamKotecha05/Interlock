from collections import Counter

from fastapi import FastAPI, HTTPException

from interlock.actions.execution import ExecutionConflictError, ExecutionDeniedError
from interlock.actions.models import (
    ActionAssessment,
    ActionProposal,
    ActionReviewResolutionResult,
    ExecuteActionRequest,
    ExecutionReceipt,
    ResolveActionReview,
    TraceDetail,
)
from interlock.actions.reviews import ReviewConflictError, ReviewPermissionError
from interlock.actions.store import ActionStore
from interlock.config import get_database_url
from interlock.domain.assessment import Assessment, InteractionEnvelope
from interlock.domain.ledger import LedgerReplay
from interlock.domain.metrics import DashboardSummary
from interlock.domain.review import ReviewQueue, ReviewResolution, ReviewStatus, ReviewTask
from interlock.persistence.database import create_database_engine
from interlock.persistence.ledger import LedgerRepository
from interlock.persistence.reviews import ReviewRepository
from interlock.services.action_control import ActionControlService, ProposalConflictError
from interlock.services.assessment import AssessmentService


def create_app(database_url: str | None = None) -> FastAPI:
    app = FastAPI(title="Interlock API", version="0.1.0")
    assessment_service = AssessmentService()
    engine = create_database_engine(database_url or get_database_url())
    ledger = LedgerRepository(engine)
    reviews = ReviewRepository(engine)
    action_control = ActionControlService(ActionStore(engine), ledger)

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "interlock-api"}

    @app.post("/api/v1/assess", response_model=Assessment)
    def assess_interaction(envelope: InteractionEnvelope) -> Assessment:
        assessment = assessment_service.assess(envelope)
        if assessment.decision.value == "hold":
            task = reviews.create_for_assessment(assessment)
            assessment.review_task_id = task.review_id
        ledger.append(
            trace_id=assessment.trace_id,
            event_type="assessment.completed",
            payload=assessment.model_dump(mode="json"),
        )
        if assessment.review_task_id:
            ledger.append(
                trace_id=assessment.trace_id,
                event_type="review.opened",
                payload={"review_id": assessment.review_task_id},
            )
        return assessment

    @app.post("/api/v1/actions/propose", response_model=ActionAssessment)
    def propose_action(proposal: ActionProposal) -> ActionAssessment:
        try:
            return action_control.propose(proposal)
        except ProposalConflictError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    @app.get("/api/v1/traces/{trace_id}", response_model=TraceDetail)
    def get_trace(trace_id: str) -> TraceDetail:
        trace = action_control.get_trace(trace_id)
        if trace is None:
            raise HTTPException(status_code=404, detail="Trace not found")
        return trace

    @app.get("/api/v1/traces/{trace_id}/events", response_model=LedgerReplay)
    def get_trace_events(trace_id: str) -> LedgerReplay:
        events = action_control.events(trace_id)
        if events is None:
            raise HTTPException(status_code=404, detail="Trace not found")
        return events

    @app.post(
        "/api/v1/reviews/{review_id}/resolve-action",
        response_model=ActionReviewResolutionResult,
    )
    def resolve_action_review(
        review_id: str,
        resolution: ResolveActionReview,
    ) -> ActionReviewResolutionResult:
        try:
            result = action_control.resolve_review(review_id, resolution)
        except ReviewConflictError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        except ReviewPermissionError as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        if result is None:
            raise HTTPException(status_code=404, detail="Action review not found")
        return result

    @app.post("/api/v1/actions/{action_id}/execute", response_model=ExecutionReceipt)
    def execute_action(action_id: str, request: ExecuteActionRequest) -> ExecutionReceipt:
        try:
            receipt = action_control.execute(action_id, request)
        except ExecutionConflictError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        except ExecutionDeniedError as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        if receipt is None:
            raise HTTPException(status_code=404, detail="Action not found")
        return receipt

    @app.get("/api/v1/ledger/{trace_id}", response_model=LedgerReplay)
    def replay_ledger(trace_id: str) -> LedgerReplay:
        return LedgerReplay(trace_id=trace_id, events=ledger.events_for_trace(trace_id))

    @app.get("/api/v1/reviews", response_model=ReviewQueue)
    def list_reviews(status: ReviewStatus | None = None) -> ReviewQueue:
        return ReviewQueue(tasks=reviews.list(status))

    @app.post("/api/v1/reviews/{review_id}/resolve", response_model=ReviewTask)
    def resolve_review(review_id: str, resolution: ReviewResolution) -> ReviewTask:
        task = reviews.resolve(review_id, resolution)
        if task is None:
            raise HTTPException(status_code=404, detail="Review task not found")
        ledger.append(
            trace_id=task.trace_id,
            event_type="review.resolved",
            payload={
                "review_id": task.review_id,
                "status": task.status.value,
                "reviewer_id": task.reviewer_id,
            },
        )
        return task

    @app.get("/api/v1/dashboard/summary", response_model=DashboardSummary)
    def dashboard_summary() -> DashboardSummary:
        assessments = ledger.assessments()
        decision_counts = Counter(assessment.decision.value for assessment in assessments)
        total = len(assessments)
        tier_zero_rate = (
            sum(assessment.tiers_used == [0] for assessment in assessments) / total if total else 0
        )
        average_latency_ms = (
            sum(assessment.latency_ms for assessment in assessments) / total if total else 0
        )
        return DashboardSummary(
            total_interactions=total,
            decision_counts=dict(sorted(decision_counts.items())),
            tier_zero_rate=tier_zero_rate,
            pending_reviews=len(reviews.list(ReviewStatus.PENDING)),
            average_latency_ms=average_latency_ms,
        )

    return app


app = create_app()
