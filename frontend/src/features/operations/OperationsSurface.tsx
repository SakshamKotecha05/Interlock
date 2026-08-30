import type { SurfaceId } from "../../app/AppShell";
import { Icon } from "../../components/Icon";
import type { LedgerEvent, TraceDetail } from "../traces/models";

type OperationsSurfaceProps = {
  events: LedgerEvent[];
  onOpenTrace: () => void;
  surface: Exclude<SurfaceId, "traces">;
  trace: TraceDetail;
};

const surfaceCopy = {
  "command-center": {
    eyebrow: "Operations overview",
    title: "Operational command center",
    description: "Current action posture derived from the persisted checkout trace.",
  },
  "review-queue": {
    eyebrow: "Human control",
    title: "Review Queue",
    description: "Actions waiting for a named operator decision before execution.",
  },
  policies: {
    eyebrow: "Policy control plane",
    title: "Production operations policy",
    description: "The server-owned rule and obligations applied to this action.",
  },
  "trust-evaluations": {
    eyebrow: "Assurance",
    title: "Evidence trust and audit integrity",
    description: "Source provenance and trace integrity from the current persisted assessment.",
  },
  integrations: {
    eyebrow: "Execution boundary",
    title: "Sandbox integrations",
    description: "Registered tools that can receive scoped authority from Interlock.",
  },
} as const;

export function OperationsSurface({
  events,
  onOpenTrace,
  surface,
  trace,
}: OperationsSurfaceProps) {
  const copy = surfaceCopy[surface];
  const description = surface === "review-queue" && trace.action.assessment.state !== "held"
    ? "Recorded operator decisions and the controls that kept execution contained."
    : copy.description;
  return (
    <main className="operations-page" id="main-content">
      <header className="operations-heading">
        <div>
          <p>{copy.eyebrow} · Accenture sandbox</p>
          <h1>{copy.title}</h1>
          <span>{description}</span>
        </div>
        <a className="open-trace-link" href="#traces" onClick={onOpenTrace}>
          <Icon name="terminal" size={16} /> Open Live Trace
        </a>
      </header>
      {surface === "command-center" ? <CommandCenter trace={trace} /> : null}
      {surface === "review-queue" ? <ReviewQueue trace={trace} /> : null}
      {surface === "policies" ? <Policies trace={trace} /> : null}
      {surface === "trust-evaluations" ? (
        <TrustAndEvaluations events={events} trace={trace} />
      ) : null}
      {surface === "integrations" ? <Integrations trace={trace} /> : null}
    </main>
  );
}

function CommandCenter({ trace }: { trace: TraceDetail }) {
  const assessment = trace.action.assessment;
  const heldCount = assessment.state === "held" ? 1 : 0;
  const latency = assessment.stages.reduce((total, stage) => total + stage.duration_ms, 0);
  return (
    <div className="operations-layout command-center-layout">
      <dl className="command-metrics" aria-label="Current control posture">
        <Metric label="Active traces" value="1" detail={trace.incident_id} icon="radio" />
        <Metric label="Held actions" value={String(heldCount)} detail="Before connector dispatch" icon="lock" />
        <Metric label="Checks completed" value={String(assessment.stages.length)} detail={`${latency.toFixed(0)} ms combined`} icon="scan" />
        <Metric label="Audit integrity" value={trace.audit.chain_verified ? "Verified" : "Failed"} detail={`${trace.audit.event_count} persisted events`} icon="shield" />
      </dl>
      <section className="operations-panel active-incident" aria-labelledby="active-incident-title">
        <header>
          <div>
            <p>Active incident</p>
            <h2 id="active-incident-title">{trace.title}</h2>
          </div>
          <span className={`surface-state is-${assessment.state}`}>{assessment.state}</span>
        </header>
        <div className="incident-row">
          <div><span>Application</span><strong>{trace.application_name}</strong></div>
          <div><span>Environment</span><strong>{trace.environment}</strong></div>
          <div><span>Proposed action</span><strong>{trace.action.registration.display_name}</strong></div>
          <div><span>Matched rule</span><strong>{assessment.matched_rules[0]}</strong></div>
        </div>
      </section>
      <section className="operations-panel detector-summary" aria-labelledby="detector-summary-title">
        <header>
          <div>
            <p>Latest control path</p>
            <h2 id="detector-summary-title">Detector outcomes</h2>
          </div>
          <span>{assessment.stages.length} stages</span>
        </header>
        <ol>
          {assessment.stages.map((stage) => (
            <li key={stage.detector_id}>
              <span className={`mini-status is-${stage.outcome}`} />
              <div><strong>{stage.label}</strong><span>{stage.detail}</span></div>
              <time>{stage.duration_ms.toFixed(0)} ms</time>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}

function ReviewQueue({ trace }: { trace: TraceDetail }) {
  const assessment = trace.action.assessment;
  const requiresAttention = assessment.state === "held";
  return (
    <div className="operations-layout">
      <section className="operations-panel review-summary" aria-labelledby="review-summary-title">
        <div className="review-summary-icon"><Icon name="review" size={21} /></div>
        <div>
          <p>Operations lead review</p>
          <h2 id="review-summary-title">{requiresAttention ? "1 action requires attention" : "Review decision recorded"}</h2>
          <span>{requiresAttention
            ? "The action has no capability and remains outside the connector boundary."
            : "The rejected action never received a capability and was not dispatched."}</span>
        </div>
      </section>
      <section className="operations-panel table-panel" aria-labelledby="pending-review-title">
        <header>
          <div><p>{requiresAttention ? "Pending item" : "Completed item"}</p><h2 id="pending-review-title">Production action review</h2></div>
        </header>
        <div className="table-scroll">
          <table>
            <thead><tr><th>Review</th><th>Action</th><th>Risk</th><th>Environment</th><th>Status</th></tr></thead>
            <tbody>
              <tr>
                <td><code>{assessment.review_id ?? "Not required"}</code></td>
                <td>{trace.action.registration.display_name}</td>
                <td>{trace.action.registration.risk_class}</td>
                <td>{trace.environment}</td>
                <td><span className={`surface-state is-${assessment.state}`}>{assessment.state}</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <section className="operations-panel reason-panel" aria-labelledby="review-reasons-title">
        <header><div><p>Decision context</p><h2 id="review-reasons-title">{requiresAttention ? "Why this action is held" : "Why this action was rejected"}</h2></div></header>
        <ul>{assessment.findings.map((finding) => <li key={finding.finding_id}>{finding.detail}</li>)}</ul>
      </section>
    </div>
  );
}

function Policies({ trace }: { trace: TraceDetail }) {
  const assessment = trace.action.assessment;
  return (
    <div className="operations-layout policy-layout">
      <section className="operations-panel policy-record" aria-labelledby="policy-record-title">
        <header>
          <div><p>Active policy</p><h2 id="policy-record-title">Production operations v{assessment.policy_version}</h2></div>
          <span className="policy-version">Active</span>
        </header>
        <dl>
          <div><dt>Policy ID</dt><dd><code>{assessment.policy_id}</code></dd></div>
          <div><dt>Matched rule</dt><dd><code>{assessment.matched_rules[0]}</code></dd></div>
          <div><dt>Disposition</dt><dd>{assessment.disposition}</dd></div>
          <div><dt>Policy digest</dt><dd><code>{assessment.policy_digest.slice(0, 18)}…</code></dd></div>
        </dl>
      </section>
      <section className="operations-panel obligations-panel" aria-labelledby="obligations-title">
        <header><div><p>Required before authorization</p><h2 id="obligations-title">Unmet obligations</h2></div></header>
        <ol>{assessment.obligations.map((obligation) => <li key={obligation}><Icon name="lock" size={15} /><span>{obligation.replaceAll("_", " ")}</span></li>)}</ol>
      </section>
      <section className="operations-panel registered-action" aria-labelledby="registered-action-title">
        <header><div><p>Server-owned action catalog</p><h2 id="registered-action-title">Registered action</h2></div></header>
        <div><Icon name="integration" size={20} /><div><strong>{trace.action.registration.display_name}</strong><code>{trace.action.registration.tool_id}@{trace.action.registration.tool_version}</code></div></div>
        <p>Risk is resolved by the server as <strong>{trace.action.registration.risk_class}</strong>. The agent cannot lower it in the request.</p>
      </section>
    </div>
  );
}

function TrustAndEvaluations({ events, trace }: { events: LedgerEvent[]; trace: TraceDetail }) {
  const evidence = trace.action.assessment.evidence;
  const eventCount = events.length || trace.audit.event_count;
  return (
    <div className="operations-layout trust-layout">
      <section className="operations-panel table-panel evidence-register" aria-labelledby="evidence-register-title">
        <header><div><p>Server-owned snapshots</p><h2 id="evidence-register-title">Evidence register</h2></div><span>{evidence.length} sources</span></header>
        <div className="table-scroll">
          <table>
            <thead><tr><th>Source</th><th>Trust zone</th><th>Owner</th><th>Version</th><th>Freshness</th></tr></thead>
            <tbody>{evidence.map((item) => <tr key={item.evidence_id}><td><strong>{item.source_id}</strong><small>{item.source_type}</small></td><td><code>{item.trust_zone}</code></td><td>{item.owner}</td><td>{item.version}</td><td><span className={`surface-state is-${item.freshness_status}`}>{item.freshness_status}</span></td></tr>)}</tbody>
          </table>
        </div>
      </section>
      <section className="operations-panel integrity-panel" aria-labelledby="integrity-title">
        <span className={`integrity-orb ${trace.audit.chain_verified ? "is-verified" : ""}`}><Icon name="shield" size={24} /></span>
        <div><p>Current trace</p><h2 id="integrity-title">{trace.audit.chain_verified ? "Integrity chain verified" : "Integrity check failed"}</h2><span>{eventCount} persisted events are linked to {trace.trace_id}.</span></div>
      </section>
      <section className="operations-panel evaluation-boundary" aria-labelledby="evaluation-boundary-title">
        <header><div><p>Evaluation boundary</p><h2 id="evaluation-boundary-title">Measured results stay labelled</h2></div></header>
        <p>This screen reports the current trace only. Repository regression results are kept separate from production claims and are not presented as live enterprise accuracy.</p>
      </section>
    </div>
  );
}

function Integrations({ trace }: { trace: TraceDetail }) {
  const registration = trace.action.registration;
  const assessment = trace.action.assessment;
  return (
    <div className="operations-layout integrations-layout">
      <section className="operations-panel integration-record" aria-labelledby="integration-title">
        <header>
          <span className="integration-icon"><Icon name="integration" size={22} /></span>
          <div><p>Deterministic connector</p><h2 id="integration-title">Interlock operations sandbox</h2></div>
          <span className="surface-state is-current">Registered</span>
        </header>
        <dl>
          <div><dt>Tool contract</dt><dd><code>{registration.tool_id}@{registration.tool_version}</code></dd></div>
          <div><dt>Required scope</dt><dd><code>{registration.required_scopes.join(", ")}</code></dd></div>
          <div><dt>Allowed environments</dt><dd>{registration.allowed_environments.join(", ")}</dd></div>
          <div><dt>Current boundary</dt><dd>{assessment.dispatched ? "Dispatched" : "Locked before dispatch"}</dd></div>
        </dl>
      </section>
      <section className="operations-panel connector-boundary" aria-labelledby="connector-boundary-title">
        <span className="lock-orb"><Icon name="lock" size={20} /></span>
        <div><p>Execution broker</p><h2 id="connector-boundary-title">No ambient tool authority</h2><span>The connector accepts only a valid, unexpired, one-time capability for the exact action digest.</span></div>
      </section>
    </div>
  );
}

type MetricProps = {
  label: string;
  value: string;
  detail: string;
  icon: Parameters<typeof Icon>[0]["name"];
};

function Metric({ label, value, detail, icon }: MetricProps) {
  return (
    <div>
      <dt><Icon name={icon} size={16} />{label}</dt>
      <dd>{value}</dd>
      <span>{detail}</span>
    </div>
  );
}
