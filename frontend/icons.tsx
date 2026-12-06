// Line icons for the floating toolbar, drawn on a 24 px grid with one stroke weight.
import type { ReactElement } from "react";

export type IconName = "view" | "style" | "theme" | "filters" | "findings" | "metrics" | "ask" | "send";

const PATHS: Record<IconName, ReactElement> = {
  // stacked layers: the graph view
  view: (
    <>
      <path d="M12 4 20.5 8.5 12 13 3.5 8.5Z" />
      <path d="m3.5 12.5 8.5 4.5 8.5-4.5" />
      <path d="m3.5 16.5 8.5 4.5 8.5-4.5" />
    </>
  ),
  // a four-point spark: how the graph is drawn
  style: <path d="M12 3.5Q12.9 11.1 20.5 12 12.9 12.9 12 20.5 11.1 12.9 3.5 12 11.1 11.1 12 3.5Z" />,
  // half-filled disc: the palette
  theme: (
    <>
      <circle cx="12" cy="12" r="8" />
      <path d="M12 4a8 8 0 0 1 0 16Z" fill="currentColor" stroke="none" />
    </>
  ),
  filters: (
    <>
      <path d="M4 7.5h9.5M18.5 7.5H20M4 16.5h1.5M10.5 16.5H20" />
      <circle cx="16" cy="7.5" r="2.5" />
      <circle cx="8" cy="16.5" r="2.5" />
    </>
  ),
  // checked lines: citation-gated findings
  findings: <path d="m4 7.5 1.7 1.7L9 5.9M12.5 7.5H20M4 16.5l1.7 1.7L9 14.9M12.5 16.5H20" />,
  metrics: <path d="M5.5 20v-8M12 20V5M18.5 20v-5" />,
  ask: (
    <>
      <circle cx="11" cy="11" r="6.5" />
      <path d="m16 16 4 4" />
    </>
  ),
  send: <path d="M12 18.5v-13M6.5 11 12 5.5l5.5 5.5" />,
};

export function Icon({ name }: { name: IconName }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.6}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {PATHS[name]}
    </svg>
  );
}
