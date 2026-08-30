// @vitest-environment jsdom

import "@testing-library/jest-dom/vitest";

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ReviewConfirmation } from "./ReviewConfirmation";

afterEach(cleanup);

describe("ReviewConfirmation", () => {
  it("requires an explicit reviewer confirmation and supports cancellation", () => {
    const onCancel = vi.fn();
    const onConfirm = vi.fn();
    render(
      <ReviewConfirmation
        busy={false}
        onCancel={onCancel}
        onConfirm={onConfirm}
        open
      />,
    );

    expect(screen.getByRole("dialog")).toBeVisible();
    expect(screen.getByRole("button", { name: "Cancel" })).toHaveFocus();
    fireEvent.click(screen.getByRole("button", { name: "Record rejection" }));

    expect(onConfirm).toHaveBeenCalledOnce();
    expect(onCancel).not.toHaveBeenCalled();
  });
});
