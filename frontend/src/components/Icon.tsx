import type { ReactNode, SVGProps } from "react";

type IconName =
  | "activity"
  | "arrow"
  | "audit"
  | "check"
  | "chevron"
  | "clock"
  | "dashboard"
  | "file"
  | "fingerprint"
  | "integration"
  | "lock"
  | "menu"
  | "policy"
  | "radio"
  | "reject"
  | "review"
  | "scan"
  | "search"
  | "shield"
  | "shield-alert"
  | "spark"
  | "terminal"
  | "warning";

type IconProps = SVGProps<SVGSVGElement> & { name: IconName; size?: number };

export function Icon({ name, size = 18, ...props }: IconProps) {
  const common = { fill: "none", stroke: "currentColor", strokeWidth: 1.7, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  const paths: Record<IconName, ReactNode> = {
    activity: <><path {...common} d="M3 12h3l2-7 4 14 2-7h7" /></>,
    arrow: <><path {...common} d="M5 12h13M13 6l6 6-6 6" /></>,
    audit: <><rect {...common} x="5" y="3" width="14" height="18" rx="1" /><path {...common} d="M8 8h8M8 12h8M8 16h5" /></>,
    check: <><path {...common} d="m5 12 4 4L19 6" /></>,
    chevron: <><path {...common} d="m9 18 6-6-6-6" /></>,
    clock: <><circle {...common} cx="12" cy="12" r="8" /><path {...common} d="M12 7v5l3 2" /></>,
    dashboard: <><rect {...common} x="3" y="3" width="7" height="7" rx="1" /><rect {...common} x="14" y="3" width="7" height="7" rx="1" /><rect {...common} x="3" y="14" width="7" height="7" rx="1" /><rect {...common} x="14" y="14" width="7" height="7" rx="1" /></>,
    file: <><path {...common} d="M6 3h8l4 4v14H6z" /><path {...common} d="M14 3v5h5M9 13h6M9 17h4" /></>,
    fingerprint: <><path {...common} d="M7 9a5 5 0 0 1 10 0c0 5-1 9-3 12M5 12c0 4 1 7 3 9M9 11c0 5 .5 7 2 10M12 7a3 3 0 0 1 3 3c0 4-.4 6-1 8" /></>,
    integration: <><path {...common} d="M8 3v4M16 3v4M5 7h14v5a7 7 0 0 1-14 0zM12 19v2" /></>,
    lock: <><rect {...common} x="5" y="10" width="14" height="11" rx="2" /><path {...common} d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3" /></>,
    menu: <><path {...common} d="M4 7h16M4 12h16M4 17h16" /></>,
    policy: <><path {...common} d="M12 3 4.5 6v5c0 4.7 3.1 8.4 7.5 10 4.4-1.6 7.5-5.3 7.5-10V6L12 3Z" /><path {...common} d="M9 12h6M12 9v6" /></>,
    radio: <><circle {...common} cx="12" cy="12" r="2" /><path {...common} d="M8.5 8.5a5 5 0 0 0 0 7M15.5 8.5a5 5 0 0 1 0 7M5.5 5.5a9 9 0 0 0 0 13M18.5 5.5a9 9 0 0 1 0 13" /></>,
    reject: <><circle {...common} cx="12" cy="12" r="9" /><path {...common} d="m9 9 6 6M15 9l-6 6" /></>,
    review: <><path {...common} d="M12 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z" /><path {...common} d="M4 21c.7-4 3.4-6 8-6s7.3 2 8 6" /></>,
    scan: <><path {...common} d="M4 7V4h3M17 4h3v3M20 17v3h-3M7 20H4v-3M8 9h8M8 12h8M8 15h5" /></>,
    search: <><circle {...common} cx="11" cy="11" r="7" /><path {...common} d="m16 16 5 5" /></>,
    shield: <><path {...common} d="M12 3 5 6v5c0 4.7 3.1 8.3 7 10 3.9-1.7 7-5.3 7-10V6l-7-3Z" /><path {...common} d="m9 12 2 2 4-4" /></>,
    "shield-alert": <><path {...common} d="M12 3 5 6v5c0 4.7 3.1 8.3 7 10 3.9-1.7 7-5.3 7-10V6l-7-3Z" /><path {...common} d="M12 8v5M12 16h.01" /></>,
    spark: <><path {...common} d="m12 3 1.6 5.4L19 10l-5.4 1.6L12 17l-1.6-5.4L5 10l5.4-1.6L12 3Z" /></>,
    terminal: <><rect {...common} x="3" y="4" width="18" height="16" rx="2" /><path {...common} d="m7 9 3 3-3 3M13 15h4" /></>,
    warning: <><path {...common} d="M12 3 2.8 20h18.4L12 3Z" /><path {...common} d="M12 9v4M12 17h.01" /></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" {...props}>{paths[name]}</svg>;
}
