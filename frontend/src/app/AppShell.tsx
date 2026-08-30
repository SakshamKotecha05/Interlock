import { useEffect, useState, type ReactNode } from "react";

import { BrandMark } from "../components/BrandMark";
import { Icon } from "../components/Icon";

export type SurfaceId =
  | "command-center"
  | "traces"
  | "review-queue"
  | "policies"
  | "trust-evaluations"
  | "integrations";

const navigation: ReadonlyArray<readonly [SurfaceId, string, Parameters<typeof Icon>[0]["name"]]> = [
  ["command-center", "Command Center", "dashboard"],
  ["traces", "Traces", "terminal"],
  ["review-queue", "Review Queue", "review"],
  ["policies", "Policies", "policy"],
  ["trust-evaluations", "Trust and Evaluations", "shield"],
  ["integrations", "Integrations", "integration"],
] as const;

type AppShellProps = {
  activeSurface: SurfaceId;
  children: ReactNode;
  onSurfaceChange: (surface: SurfaceId) => void;
};

export function AppShell({ activeSurface, children, onSurfaceChange }: AppShellProps) {
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    if (!menuOpen) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMenuOpen(false);
    };
    document.addEventListener("keydown", closeOnEscape);
    return () => document.removeEventListener("keydown", closeOnEscape);
  }, [menuOpen]);

  return (
    <div className="interlock-app">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="global-header">
        <div className="brand-group">
          <button
            aria-expanded={menuOpen}
            aria-controls="product-navigation"
            aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
            className="menu-button"
            onClick={() => setMenuOpen((current) => !current)}
            type="button"
          >
            <Icon name={menuOpen ? "reject" : "menu"} size={18} />
          </button>
          <a
            aria-label="Interlock command center"
            className="interlock-logo"
            href="#command-center"
            onClick={() => onSurfaceChange("command-center")}
          >
            <BrandMark />
            <strong>interlock</strong>
          </a>
        </div>
        <p className="global-context-copy">Agentic operations · Live control plane</p>
        <div className="header-context">
          <span className="sandbox-copy">Accenture sandbox</span>
          <button
            aria-label="Asha Nair, Operations Lead, Accenture sandbox"
            className="profile-avatar"
            data-profile="Asha Nair · Operations Lead · Accenture sandbox"
            type="button"
          >
            AN
          </button>
        </div>
      </header>
      <aside
        aria-label="Product navigation"
        className={`navigation-drawer ${menuOpen ? "is-open" : ""}`}
        id="product-navigation"
        inert={!menuOpen}
      >
        <div className="drawer-heading">
          <span>Operations control plane</span>
          <strong>Enterprise sandbox</strong>
        </div>
        <nav>
          {navigation.map(([id, label, icon]) => (
            <a
              aria-current={id === activeSurface ? "page" : undefined}
              className={id === activeSurface ? "is-current" : ""}
              href={`#${id}`}
              key={id}
              onClick={() => {
                onSurfaceChange(id);
                setMenuOpen(false);
              }}
            >
              <Icon name={icon} size={18} />
              <span>{label}</span>
            </a>
          ))}
        </nav>
        <p>One working integration: the deterministic checkout operations sandbox.</p>
      </aside>
      {menuOpen ? <button className="drawer-scrim" aria-label="Close navigation overlay" onClick={() => setMenuOpen(false)} type="button" /> : null}
      {children}
    </div>
  );
}
