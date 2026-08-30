import { ActionGate } from "../../components/ActionGate";
import { AuditViews } from "../../components/AuditViews";
import { EvidenceConversation } from "../../components/EvidenceConversation";
import { Icon } from "../../components/Icon";
import { StageRail } from "../../components/StageRail";
import type { AuditView, LedgerEvent, TraceDetail } from "./models";

type TraceWorkspaceProps = {
  trace: TraceDetail;
  events: LedgerEvent[];
  auditView: AuditView;
  isReviewing: boolean;
  onAuditViewChange: (view: AuditView) => void;
  onReject: () => void;
};

export function TraceWorkspace({
  trace,
  events,
  auditView,
  isReviewing,
  onAuditViewChange,
  onReject,
}: TraceWorkspaceProps) {
  const assessment = trace.action.assessment;
  const held = assessment.state === "held";

  function focusDecision() {
    document.getElementById("decision-workspace")?.scrollIntoView({ behavior: "smooth" });
  }

  return (
    <main className="trace-page" id="main-content">
      <header className="trace-heading">
        <span className="brand-chevron" aria-hidden="true">&gt;</span>
        <div>
          <p className="trace-eyebrow">Live trace · {trace.incident_id} · Action 01</p>
          <div className="trace-title-line">
            <h1>{trace.title}</h1>
            <span className={`status-orb ${assessment.state}`} title={held ? "Held before tool dispatch" : assessment.state}>
              <Icon name={assessment.state === "rejected" ? "reject" : "lock"} size={18} />
            </span>
          </div>
          <div className="trace-identity">
            <span className="agent-glyph"><Icon name="terminal" size={15} /></span>
            <div className="trace-identity-name">
              <strong>{trace.application_name}</strong>
              <span>Agent workload</span>
            </div>
            <dl>
              <div><dt>Environment</dt><dd>{trace.environment}</dd></div>
              <div><dt>Policy</dt><dd>v{assessment.policy_version}</dd></div>
              <div><dt>Trace</dt><dd>{trace.trace_id}</dd></div>
            </dl>
          </div>
        </div>
        <div className="trace-actions">
          <button type="button" onClick={() => onAuditViewChange("receipt")}>
            <Icon name="file" size={16} />Audit receipt
          </button>
          <button className="is-primary" type="button" onClick={focusDecision}>
            <Icon name="review" size={16} />Review decision
          </button>
        </div>
      </header>
      <div className="trace-grid">
        <StageRail stages={assessment.stages} />
        <EvidenceConversation trace={trace} />
        <ActionGate trace={trace} isReviewing={isReviewing} onReject={onReject} />
        <AuditViews trace={trace} events={events} view={auditView} onChange={onAuditViewChange} />
      </div>
    </main>
  );
}
