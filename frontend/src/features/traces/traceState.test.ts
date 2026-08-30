import { describe, expect, it } from "vitest";

import { traceFixture } from "../../test/traceFixture";
import { initialTraceState, traceReducer } from "./traceState";

describe("traceReducer", () => {
  it("opens a loaded trace in live mode with Receipt selected", () => {
    const state = traceReducer(initialTraceState, {
      type: "trace.loaded",
      trace: traceFixture,
    });

    expect(state.mode).toBe("live");
    expect(state.auditView).toBe("receipt");
    expect(state.trace?.trace_id).toBe("trc_7fc2a9");
  });

  it("keeps failed requests unavailable instead of inventing a successful trace", () => {
    const state = traceReducer(initialTraceState, {
      type: "trace.failed",
      message: "Interlock API is unavailable.",
    });

    expect(state.mode).toBe("unavailable");
    expect(state.trace).toBeNull();
    expect(state.message).toBe("Interlock API is unavailable.");
  });
});
