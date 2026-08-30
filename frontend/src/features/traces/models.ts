export type ActionState =
  | "proposed"
  | "assessing"
  | "held"
  | "blocked"
  | "approved"
  | "rejected"
  | "capability_issued"
  | "executing"
  | "executed"
  | "failed";

export type AuditView = "milestones" | "events" | "receipt";

export type ActionProposal = {
  action_id: string;
  application_id: string;
  actor_id: string;
  tool_id: string;
  tool_version: string;
  parameters: Record<string, unknown>;
  target_resource: string;
  expected_resource_version: string;
  reason: string;
  evidence_references: string[];
  idempotency_key: string;
};

export type ActionContext = {
  tenant_id: string;
  policy_id: string;
  policy_version: number;
  evidence_snapshot_ids: string[];
};

export type RegisteredAction = {
  tool_id: string;
  tool_version: string;
  display_name: string;
  risk_class: "low" | "medium" | "high" | "critical";
  reversibility: "read_only" | "reversible" | "consequential" | "irreversible";
  allowed_environments: string[];
  required_scopes: string[];
  default_review_role: string;
};

export type DetectorStage = {
  detector_id: string;
  label: string;
  status: "success" | "timeout" | "unavailable" | "abstain" | "skipped";
  duration_ms: number;
  detail: string;
  outcome: "verified" | "warning" | "blocked" | "neutral";
};

export type ActionFinding = {
  finding_id: string;
  risk_type: string;
  severity: "low" | "medium" | "high" | "critical";
  reason_code: string;
  detector_id: string;
  evidence_references: string[];
  detail: string;
};

export type EvidenceSnapshot = {
  evidence_id: string;
  source_id: string;
  source_type: string;
  trust_zone: string;
  owner: string;
  version: string;
  retrieved_at: string;
  freshness_status: "current" | "stale" | "unknown";
  content_digest: string;
  excerpt: string;
};

export type ActionAssessment = {
  trace_id: string;
  action_id: string;
  state: ActionState;
  disposition: "allow" | "hold" | "block";
  policy_id: string;
  policy_version: number;
  policy_digest: string;
  matched_rules: string[];
  obligations: string[];
  findings: ActionFinding[];
  stages: DetectorStage[];
  evidence: EvidenceSnapshot[];
  action_digest: string;
  review_id: string | null;
  capability: string | null;
  dispatched: boolean;
  created_at: string;
};

export type TraceDetail = {
  trace_id: string;
  incident_id: string;
  title: string;
  application_name: string;
  environment: string;
  sandbox: boolean;
  action: {
    proposal: ActionProposal;
    context: ActionContext;
    registration: RegisteredAction;
    assessment: ActionAssessment;
  };
  audit: {
    chain_verified: boolean;
    event_count: number;
  };
};

export type LedgerEvent = {
  trace_id: string;
  event_type: string;
  payload: Record<string, unknown>;
  previous_hash: string | null;
  event_hash: string;
  created_at: string;
};
