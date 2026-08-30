import type { AuditView, LedgerEvent, TraceDetail } from "../features/traces/models";
import { Icon } from "./Icon";

type AuditViewsProps = {
  trace: TraceDetail;
  events: LedgerEvent[];
  view: AuditView;
  onChange: (view: AuditView) => void;
};

const choices: { id: AuditView; label: string }[] = [
  { id: "milestones", label: "Milestones" },
  { id: "events", label: "Event stream" },
  { id: "receipt", label: "Receipt" },
];

export function AuditViews({ trace, events, view, onChange }: AuditViewsProps) {
  return (
    <section className="trace-surface audit-surface" aria-labelledby="audit-title">
      <header className="audit-heading">
        <h2 id="audit-title">Audit and execution history</h2>
        <div className="audit-tabs" aria-label="Audit display style">
          {choices.map((choice) => (
            <button
              aria-pressed={view === choice.id}
              key={choice.id}
              onClick={() => onChange(choice.id)}
              type="button"
            >
              {choice.label}
            </button>
          ))}
        </div>
      </header>
      {view === "receipt" ? <Receipt trace={trace} /> : null}
      {view === "events" ? <EventStream events={events} /> : null}
      {view === "milestones" ? <Milestones state={trace.action.assessment.state} /> : null}
    </section>
  );
}

function Receipt({ trace }: { trace: TraceDetail }) {
  const assessment = trace.action.assessment;
  return (
    <article className="audit-receipt">
      <header>
        <div>
          <strong>Authorization receipt</strong>
          <span>AR-{trace.incident_id}-01</span>
        </div>
        <span>Recorded before dispatch</span>
      </header>
      <dl>
        <div><dt>Action fingerprint</dt><dd><code>{assessment.action_digest.slice(0, 14)}…</code></dd></div>
        <div><dt>Policy evaluation</dt><dd>{assessment.matched_rules[0]} · v{assessment.policy_version}</dd></div>
        <div><dt>Evidence captured</dt><dd>{assessment.evidence.length} server-owned snapshots</dd></div>
        <div><dt>Authorization outcome</dt><dd>{assessment.state === "rejected" ? "Rejected" : "Held"} · no tool credential issued</dd></div>
      </dl>
      <footer>
        <Icon name="shield" size={16} />
        <span>{trace.audit.chain_verified ? "Integrity chain verified" : "Integrity check failed"} across {trace.audit.event_count} persisted events</span>
      </footer>
    </article>
  );
}

function EventStream({ events }: { events: LedgerEvent[] }) {
  if (!events.length) return <p className="audit-empty">No persisted events were supplied.</p>;
  return (
    <ol className="event-stream">
      {events.map((event) => (
        <li key={event.event_hash}>
          <time>{new Date(event.created_at).toLocaleTimeString([], { hour12: false })}</time>
          <span>{event.event_type.replaceAll(".", " ")}</span>
          <code>{event.event_hash.slice(0, 8)}</code>
        </li>
      ))}
    </ol>
  );
}

function Milestones({ state }: { state: string }) {
  const items = ["Proposal", "Checks", "Held", "Decision", "Execution proof"];
  const completedCount = state === "rejected" ? 4 : 3;
  return (
    <ol className="milestones">
      {items.map((item, index) => (
        <li className={index < completedCount ? "is-complete" : ""} key={item}>
          <span>{index < completedCount ? <Icon name="check" size={15} /> : index + 1}</span>
          <strong>{item}</strong>
        </li>
      ))}
    </ol>
  );
}
