export function LedgerMark({ className = "" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 36 36" fill="none" aria-hidden="true">
      <path d="M5 9.5 18 3l13 6.5v17L18 33 5 26.5z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
      <path d="m5 15 13 6.5L31 15M5 20.5 18 27l13-6.5M18 10l7 3.5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

