import { useEffect, useRef } from "react";

import { Icon } from "./Icon";

type ReviewConfirmationProps = {
  open: boolean;
  busy: boolean;
  onCancel: () => void;
  onConfirm: () => void;
};

export function ReviewConfirmation({
  open,
  busy,
  onCancel,
  onConfirm,
}: ReviewConfirmationProps) {
  const cancelButton = useRef<HTMLButtonElement>(null);
  const dialog = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!open) return;
    const previousFocus = document.activeElement;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    cancelButton.current?.focus();
    return () => {
      document.body.style.overflow = previousOverflow;
      if (previousFocus instanceof HTMLElement) previousFocus.focus();
    };
  }, [open]);

  if (!open) return null;

  return (
    <div className="review-dialog-layer">
      <button
        aria-label="Cancel rejection"
        className="review-dialog-scrim"
        disabled={busy}
        onClick={onCancel}
        type="button"
      />
      <section
        aria-describedby="review-confirmation-copy"
        aria-labelledby="review-confirmation-title"
        aria-modal="true"
        className="review-dialog"
        onKeyDown={(event) => {
          if (event.key === "Escape" && !busy) onCancel();
          if (event.key !== "Tab") return;
          const buttons = Array.from(
            dialog.current?.querySelectorAll<HTMLButtonElement>("button:not(:disabled)") ?? [],
          );
          const first = buttons[0];
          const last = buttons.at(-1);
          if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last?.focus();
          } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first?.focus();
          }
        }}
        ref={dialog}
        role="dialog"
      >
        <span className="review-dialog-icon"><Icon name="reject" size={20} /></span>
        <p>Human review decision</p>
        <h2 id="review-confirmation-title">Reject this production action?</h2>
        <span id="review-confirmation-copy">
          The connector will remain locked. Interlock will append the reviewer decision to the persisted audit receipt.
        </span>
        <div>
          <button ref={cancelButton} disabled={busy} onClick={onCancel} type="button">
            Cancel
          </button>
          <button className="is-danger" disabled={busy} onClick={onConfirm} type="button">
            {busy ? "Recording rejection…" : "Record rejection"}
          </button>
        </div>
      </section>
    </div>
  );
}
