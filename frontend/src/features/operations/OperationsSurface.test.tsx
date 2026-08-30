// @vitest-environment jsdom

import "@testing-library/jest-dom/vitest";

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { traceFixture } from "../../test/traceFixture";
import type { TraceDetail } from "../traces/models";
import { OperationsSurface } from "./OperationsSurface";

afterEach(cleanup);

describe("OperationsSurface", () => {
  it.each([
    ["command-center", "Operational command center", "Before connector dispatch"],
    ["review-queue", "Review Queue", "review_test"],
    ["policies", "Production operations policy", "PROD-FEATURE-CONTROL-01"],
    ["trust-evaluations", "Evidence trust and audit integrity", "KB-772"],
    ["integrations", "Sandbox integrations", "feature_flags.update@1.3"],
  ] as const)("renders the %s view from the live trace", (surface, heading, evidence) => {
    render(
      <OperationsSurface
        events={[]}
        onOpenTrace={() => undefined}
        surface={surface}
        trace={traceFixture}
      />,
    );

    expect(screen.getByRole("heading", { name: heading })).toBeVisible();
    expect(screen.getByText(evidence, { exact: false })).toBeVisible();
  });

  it("shows a completed review after a held action is rejected", () => {
    const rejectedTrace: TraceDetail = {
      ...traceFixture,
      action: {
        ...traceFixture.action,
        assessment: {
          ...traceFixture.action.assessment,
          disposition: "block",
          state: "rejected",
        },
      },
    };

    render(
      <OperationsSurface
        events={[]}
        onOpenTrace={() => undefined}
        surface="review-queue"
        trace={rejectedTrace}
      />,
    );

    expect(screen.getByRole("heading", { name: "Review decision recorded" })).toBeVisible();
    expect(screen.queryByText("1 action requires attention")).not.toBeInTheDocument();
  });
});
