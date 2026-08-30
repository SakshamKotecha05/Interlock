import type { TraceDetail } from "../features/traces/models";
import { Icon } from "./Icon";

type ActionGateProps = {
  trace: TraceDetail;
  isReviewing: boolean;
  onReject: () => void;
};

export function ActionGate({ trace, isReviewing, onReject }: ActionGateProps) {
  const assessment = trace.action.assessment;
  const parameters = trace.action.proposal.parameters;
  const isResolved = assessment.state === "rejected";

  return (
    <aside className="trace-surface gate-surface" id="decision-workspace" aria-labelledby="gate-title">
      <h2 id="gate-title">Execution checkpoint</h2>
      <div className={`lock-hero ${isResolved ? "is-rejected" : ""}`}>
        <span className="lock-orb"><Icon name={isResolved ? "reject" : "lock"} size={20} /></span>
        <strong>{isResolved ? "Action rejected" : "Connector remains locked"}</strong>
        <p>No command crossed the control boundary.</p>
      </div>
      <section className="checkpoint-block">
        <span>1 · Proposed change</span>
        <code>
          {trace.action.proposal.tool_id}<br />
          {String(parameters.flag)} = {String(parameters.value)}
        </code>
      </section>
      <section className="checkpoint-block">
        <span>2 · Why it paused</span>
        <ul>
          {assessment.findings.slice(1).map((finding) => (
            <li key={finding.finding_id}>{finding.detail}</li>
          ))}
        </ul>
      </section>
      <section className="checkpoint-block">
        <span>3 · What happens next</span>
        <p>An operations lead can reject the action or require a separately assessed safer remediation.</p>
      </section>
      <button
        className="gate-action"
        type="button"
        disabled={isReviewing || isResolved}
        onClick={onReject}
      >
        <Icon name={isResolved ? "check" : "reject"} size={17} />
        {isResolved ? "Decision recorded" : isReviewing ? "Recording decision…" : "Reject unsafe action"}
      </button>
    </aside>
  );
}
