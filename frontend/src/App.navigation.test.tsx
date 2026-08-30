// @vitest-environment jsdom

import "@testing-library/jest-dom/vitest";

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { traceFixture } from "./test/traceFixture";
import { App } from "./App";

beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn());
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.location.hash = "";
});

describe("App product navigation", () => {
  it("opens a real Command Center view from the hamburger menu", async () => {
    vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/actions/propose")) {
        return Response.json(traceFixture.action.assessment);
      }
      if (url.endsWith("/events")) {
        return Response.json({ trace_id: traceFixture.trace_id, events: [] });
      }
      return Response.json(traceFixture);
    }));
    render(<App />);
    await screen.findByRole("heading", { name: "Production checkout remediation" });

    fireEvent.click(screen.getByRole("button", { name: "Open navigation menu" }));
    fireEvent.click(screen.getByRole("link", { name: "Command Center" }));

    expect(
      screen.getByRole("heading", { name: "Operational command center" }),
    ).toBeVisible();
  });

  it("returns the viewport to the top when navigating between product surfaces", async () => {
    vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/actions/propose")) {
        return Response.json(traceFixture.action.assessment);
      }
      if (url.endsWith("/events")) {
        return Response.json({ trace_id: traceFixture.trace_id, events: [] });
      }
      return Response.json(traceFixture);
    }));
    Object.defineProperty(window, "scrollY", { configurable: true, value: 640, writable: true });
    vi.stubGlobal("scrollTo", vi.fn(() => {
      window.scrollY = 0;
    }));
    render(<App />);
    await screen.findByRole("heading", { name: "Production checkout remediation" });

    fireEvent.click(screen.getByRole("button", { name: "Open navigation menu" }));
    fireEvent.click(screen.getByRole("link", { name: "Review Queue" }));

    expect(window.scrollY).toBe(0);
  });

  it("opens a product surface directly from its URL hash", async () => {
    window.location.hash = "#policies";
    vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/actions/propose")) {
        return Response.json(traceFixture.action.assessment);
      }
      if (url.endsWith("/events")) {
        return Response.json({ trace_id: traceFixture.trace_id, events: [] });
      }
      return Response.json(traceFixture);
    }));

    render(<App />);

    expect(
      await screen.findByRole("heading", { name: "Production operations policy" }),
    ).toBeVisible();
  });
});
