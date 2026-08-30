import { useCallback, useEffect, useReducer, useRef, useState } from "react";

import { AppShell, type SurfaceId } from "./app/AppShell";
import { Icon } from "./components/Icon";
import { ReviewConfirmation } from "./components/ReviewConfirmation";
import { OperationsSurface } from "./features/operations/OperationsSurface";
import { TraceWorkspace } from "./features/traces/TraceWorkspace";
import { initialTraceState, traceReducer } from "./features/traces/traceState";
import { loadSandboxTrace, loadTraceById, rejectActionReview } from "./lib/api";

const surfaceIds: SurfaceId[] = [
  "command-center",
  "traces",
  "review-queue",
  "policies",
  "trust-evaluations",
  "integrations",
];

function surfaceFromHash(): SurfaceId {
  const candidate = window.location.hash.slice(1) as SurfaceId;
  return surfaceIds.includes(candidate) ? candidate : "traces";
}

export function App() {
  const [state, dispatch] = useReducer(traceReducer, initialTraceState);
  const [isReviewing, setIsReviewing] = useState(false);
  const [confirmationOpen, setConfirmationOpen] = useState(false);
  const [activeSurface, setActiveSurface] = useState<SurfaceId>(surfaceFromHash);
  const requestId = useRef(0);

  const createTrace = useCallback(async (signal?: AbortSignal) => {
    const activeRequest = ++requestId.current;
    dispatch({ type: "trace.loading" });
    try {
      const result = await loadSandboxTrace(signal);
      if (activeRequest === requestId.current) {
        dispatch({ type: "trace.loaded", ...result });
      }
    } catch (error) {
      if (signal?.aborted || activeRequest !== requestId.current) return;
      const message = error instanceof Error ? error.message : "Interlock API is unavailable.";
      dispatch({
        type: "trace.failed",
        message: `${message} Start the API and retry. No persisted trace is being claimed.`,
      });
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void createTrace(controller.signal);
    return () => controller.abort();
  }, [createTrace]);

  useEffect(() => {
    const followHash = () => setActiveSurface(surfaceFromHash());
    window.addEventListener("hashchange", followHash);
    return () => window.removeEventListener("hashchange", followHash);
  }, []);

  useEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
  }, [activeSurface]);

  function navigateTo(surface: SurfaceId) {
    setConfirmationOpen(false);
    setActiveSurface(surface);
  }

  async function rejectUnsafeAction() {
    const trace = state.trace;
    const reviewId = trace?.action.assessment.review_id;
    if (!trace || !reviewId || isReviewing) return;
    setConfirmationOpen(false);
    setIsReviewing(true);
    try {
      await rejectActionReview(reviewId, 1);
      const refreshed = await loadTraceById(trace.trace_id);
      dispatch({ type: "trace.loaded", ...refreshed });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Review resolution failed";
      window.alert(`${message}. The action remains held.`);
    } finally {
      setIsReviewing(false);
    }
  }

  return (
    <AppShell activeSurface={activeSurface} onSurfaceChange={navigateTo}>
      {state.mode === "live" && state.trace ? (
        activeSurface === "traces" ? <>
          <TraceWorkspace
            auditView={state.auditView}
            events={state.events}
            isReviewing={isReviewing}
            onAuditViewChange={(auditView) => dispatch({ type: "audit.changed", auditView })}
            onReject={() => setConfirmationOpen(true)}
            trace={state.trace}
          />
          <ReviewConfirmation
            busy={isReviewing}
            onCancel={() => setConfirmationOpen(false)}
            onConfirm={() => void rejectUnsafeAction()}
            open={confirmationOpen}
          />
        </> : (
          <OperationsSurface
            events={state.events}
            onOpenTrace={() => navigateTo("traces")}
            surface={activeSurface}
            trace={state.trace}
          />
        )
      ) : (
        <main className="system-state" id="main-content">
          <div className={`system-state-icon is-${state.mode}`}>
            <Icon name={state.mode === "unavailable" ? "shield-alert" : "activity"} size={24} />
          </div>
          <p>{state.mode === "unavailable" ? "Live service unavailable" : "Creating persisted trace"}</p>
          <h1>{state.mode === "unavailable" ? "The action status cannot be verified." : "Interlock is evaluating the sandbox action."}</h1>
          <span aria-live="polite">{state.message}</span>
          {state.mode === "unavailable" ? (
            <button className="retry-button" onClick={() => void createTrace()} type="button">
              Retry live request
            </button>
          ) : null}
        </main>
      )}
    </AppShell>
  );
}
