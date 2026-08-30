import { afterEach, describe, expect, it, vi } from "vitest";

import { loadSandboxTrace } from "./api";

describe("loadSandboxTrace", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("creates a fresh action identity for every proposal attempt", async () => {
    const proposals: Array<{ action_id: string; idempotency_key: string }> = [];
    const fetchMock = vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
      if (init?.method === "POST") {
        const proposal = JSON.parse(String(init.body)) as {
          action_id: string;
          idempotency_key: string;
        };
        proposals.push(proposal);
        return new Response(JSON.stringify({ trace_id: `trace-${proposals.length}` }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      throw new Error("Stop after capturing the proposal");
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(loadSandboxTrace()).rejects.toThrow();
    await expect(loadSandboxTrace()).rejects.toThrow();

    expect(proposals).toHaveLength(2);
    expect(proposals[0].action_id).not.toBe(proposals[1].action_id);
    expect(proposals[0].idempotency_key).not.toBe(proposals[1].idempotency_key);
  });
});
