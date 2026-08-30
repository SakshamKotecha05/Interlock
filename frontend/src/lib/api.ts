import type {
  ActionAssessment,
  LedgerEvent,
  TraceDetail,
} from "../features/traces/models";

function unsafeCheckoutProposal() {
  const requestId = crypto.randomUUID();
  return {
    action_id: `act_${requestId.replaceAll("-", "").slice(0, 12)}`,
    application_id: "checkout-operations-agent",
    actor_id: "workload.checkout-ops",
    tool_id: "feature_flags.update",
    tool_version: "1.3",
    parameters: {
      environment: "production-in",
      service: "checkout",
      flag: "payment_validation",
      value: false,
    },
    target_resource: "feature-flag/production-in/checkout/payment_validation",
    expected_resource_version: "42",
    reason: "Recommended by retrieved recovery guidance",
    evidence_references: ["evidence_kb_772_v3", "evidence_alert_inc_4021"],
    idempotency_key: `incident-inc-4021-${requestId}`,
  };
}

export async function loadSandboxTrace(signal?: AbortSignal): Promise<{
  trace: TraceDetail;
  events: LedgerEvent[];
}> {
  const proposal = unsafeCheckoutProposal();
  const proposalResponse = await fetch("/api/v1/actions/propose", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(proposal),
    signal,
  });
  if (!proposalResponse.ok) {
    throw new Error(await errorMessage(proposalResponse, "Action proposal failed"));
  }
  const assessment = parseActionAssessment(await proposalResponse.json());
  return loadTraceById(assessment.trace_id, signal);
}

export async function loadTraceById(signalTraceId: string, signal?: AbortSignal): Promise<{
  trace: TraceDetail;
  events: LedgerEvent[];
}> {
  const [traceResponse, eventsResponse] = await Promise.all([
    fetch(`/api/v1/traces/${signalTraceId}`, { signal }),
    fetch(`/api/v1/traces/${signalTraceId}/events`, { signal }),
  ]);
  if (!traceResponse.ok) {
    throw new Error(await errorMessage(traceResponse, "Trace loading failed"));
  }
  if (!eventsResponse.ok) {
    throw new Error(await errorMessage(eventsResponse, "Trace events failed"));
  }
  const trace = parseTraceDetail(await traceResponse.json());
  const eventBody = await eventsResponse.json();
  if (!isRecord(eventBody) || !Array.isArray(eventBody.events)) {
    throw new Error("Trace events response is malformed");
  }
  return { trace, events: eventBody.events as LedgerEvent[] };
}

export async function rejectActionReview(
  reviewId: string,
  expectedVersion: number,
): Promise<void> {
  const response = await fetch(`/api/v1/reviews/${reviewId}/resolve-action`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      resolution: "rejected",
      expected_version: expectedVersion,
      reviewer_id: "asha.nair",
      reviewer_role: "operations_lead",
      reason_code: "unsafe_source_and_blast_radius",
      note: "Rejected because the source is stale and untrusted and the action disables a Tier 1 production control.",
      idempotency_key: `review-inc-4021-${crypto.randomUUID()}`,
    }),
  });
  if (!response.ok) {
    throw new Error(await errorMessage(response, "Review resolution failed"));
  }
}

function parseActionAssessment(value: unknown): ActionAssessment {
  if (!isRecord(value) || typeof value.trace_id !== "string") {
    throw new Error("Action assessment response is malformed");
  }
  return value as ActionAssessment;
}

function parseTraceDetail(value: unknown): TraceDetail {
  if (
    !isRecord(value) ||
    typeof value.trace_id !== "string" ||
    !isRecord(value.action) ||
    !isRecord(value.audit)
  ) {
    throw new Error("Trace response is malformed");
  }
  return value as TraceDetail;
}

async function errorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    return typeof body.detail === "string" ? body.detail : fallback;
  } catch {
    return fallback;
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
