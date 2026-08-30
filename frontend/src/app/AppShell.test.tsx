// @vitest-environment jsdom

import "@testing-library/jest-dom/vitest";

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AppShell } from "./AppShell";

afterEach(cleanup);

describe("AppShell navigation", () => {
  it("renders the product context as plain navbar text", () => {
    render(
      <AppShell activeSurface="traces" onSurfaceChange={() => undefined}>
        <main>Current view</main>
      </AppShell>,
    );

    const context = screen.getByText("Agentic operations · Live control plane");
    expect(context.tagName).toBe("P");
    expect(context.querySelector("svg")).not.toBeInTheDocument();
  });

  it("lets the operator open every product surface", () => {
    const onSurfaceChange = vi.fn();
    render(
      <AppShell activeSurface="traces" onSurfaceChange={onSurfaceChange}>
        <main>Current view</main>
      </AppShell>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Open navigation menu" }));
    const commandCenter = screen.getByRole("link", { name: "Command Center" });
    expect(commandCenter).toHaveAttribute("href", "#command-center");

    fireEvent.click(commandCenter);

    expect(onSurfaceChange).toHaveBeenCalledWith("command-center");
    expect(screen.getByRole("button", { name: "Open navigation menu" })).toHaveAttribute(
      "aria-expanded",
      "false",
    );
  });
});
