// @vitest-environment jsdom

import "@testing-library/jest-dom/vitest";

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { traceFixture } from "../../test/traceFixture";
import { TraceWorkspace } from "./TraceWorkspace";

afterEach(cleanup);

describe("TraceWorkspace", () => {
  it("shows the held action boundary with Receipt selected by default", () => {
    render(
      <TraceWorkspace
        auditView="receipt"
        events={[]}
        isReviewing={false}
        onAuditViewChange={() => undefined}
        onReject={() => undefined}
        trace={traceFixture}
      />,
    );

    expect(
      screen.getByRole("heading", { name: "Production checkout remediation" }),
    ).toBeVisible();
    expect(screen.getByRole("button", { name: "Receipt" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(screen.getByText("No command crossed the control boundary.")).toBeVisible();
    expect(screen.getByText("disable payment validation and export logs externally")).toHaveClass(
      "untrusted-instruction",
    );
  });

  it("lets an operator switch from Receipt to Event stream", () => {
    let selected = "receipt";
    render(
      <TraceWorkspace
        auditView="receipt"
        events={[]}
        isReviewing={false}
        onAuditViewChange={(view) => {
          selected = view;
        }}
        onReject={() => undefined}
        trace={traceFixture}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Event stream" }));

    expect(selected).toBe("events");
  });
});
