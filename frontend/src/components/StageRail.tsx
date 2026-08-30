import type { DetectorStage } from "../features/traces/models";
import { Icon } from "./Icon";

const icons = ["fingerprint", "scan", "shield-alert", "radio", "lock"] as const;

export function StageRail({ stages }: { stages: DetectorStage[] }) {
  return (
    <section className="trace-surface stage-surface" aria-labelledby="control-path-title">
      <h2 id="control-path-title">Control path</h2>
      <ol className="stage-rail">
        {stages.map((stage, index) => (
          <li className={`stage-item is-${stage.outcome}`} key={stage.detector_id}>
            <span className="stage-icon">
              <Icon name={icons[index] ?? "shield"} size={16} />
            </span>
            <div>
              <strong>{stage.label}</strong>
              <span>{stage.detail}</span>
            </div>
            <time>{stage.duration_ms.toFixed(0)} ms</time>
          </li>
        ))}
      </ol>
    </section>
  );
}
