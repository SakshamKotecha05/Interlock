import type { AuditView, LedgerEvent, TraceDetail } from "./models";

export type TraceMode = "idle" | "loading" | "live" | "unavailable";

export type TraceState = {
  mode: TraceMode;
  trace: TraceDetail | null;
  events: LedgerEvent[];
  auditView: AuditView;
  message: string;
};

export type TraceAction =
  | { type: "trace.loading" }
  | { type: "trace.loaded"; trace: TraceDetail; events?: LedgerEvent[] }
  | { type: "trace.failed"; message: string }
  | { type: "audit.changed"; auditView: AuditView };

export const initialTraceState: TraceState = {
  mode: "idle",
  trace: null,
  events: [],
  auditView: "receipt",
  message: "Ready to create the persisted sandbox trace.",
};

export function traceReducer(state: TraceState, action: TraceAction): TraceState {
  if (action.type === "trace.loading") {
    return { ...state, mode: "loading", message: "Creating the sandbox action trace…" };
  }
  if (action.type === "trace.loaded") {
    return {
      mode: "live",
      trace: action.trace,
      events: action.events ?? state.events,
      auditView: "receipt",
      message: "Persisted sandbox trace loaded.",
    };
  }
  if (action.type === "trace.failed") {
    return {
      ...state,
      mode: "unavailable",
      trace: null,
      events: [],
      message: action.message,
    };
  }
  return { ...state, auditView: action.auditView };
}
