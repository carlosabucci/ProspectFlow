import type { ReactNode } from 'react';

const glyphs: Record<string, ReactNode> = {
  dashboard: (
    <>
      <rect x="3" y="3" width="18" height="18" rx="3" />
      <path d="M3 10h18m-11 0v11" />
    </>
  ),
  table: (
    <>
      <rect x="3" y="4" width="18" height="16" rx="3" />
      <path d="M3 10h18M9 10v10m6-10v10" />
    </>
  ),
  send: <path d="m21 3-7 18-4-8-8-4 19-6ZM10 13 21 3" />,
  enrich: (
    <>
      <path d="M12 2v4m0 12v4M2 12h4m12 0h4M5 5l3 3m8 8 3 3M5 19l3-3m8-8 3-3" />
      <circle cx="12" cy="12" r="3" />
    </>
  ),
  pipeline: (
    <>
      <rect x="3" y="4" width="18" height="16" rx="3" />
      <path d="M9 8v8m6-8v4" />
    </>
  ),
  catalog: (
    <>
      <rect x="3" y="4" width="18" height="16" rx="3" />
      <path d="M8 9h8m-8 6h8" />
    </>
  ),
  report: <path d="M3 20h18M7 16V9m5 7V5m5 11v-4" />,
  language: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3a15 15 0 0 1 0 18m0-18a15 15 0 0 0 0 18" />
    </>
  ),
  chevron: <path d="m9 6 6 6-6 6" />,
  sidebar: (
    <>
      <rect x="3" y="4" width="18" height="16" rx="2" />
      <path d="M9 4v16" />
    </>
  ),
};

export function Icon({ name, size = 18 }: { name: string; size?: number }) {
  return (
    <svg
      className="ui-icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.65"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {glyphs[name]}
    </svg>
  );
}
