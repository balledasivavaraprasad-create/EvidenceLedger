import type { ReactNode } from "react";

export type BadgeTone =
  | "neutral"
  | "cobalt"
  | "jade"
  | "amber"
  | "crimson"
  | "obsidian";

const TONE_MAP: Record<BadgeTone, string> = {
  neutral: "border-[#131313]/14 bg-[#F1EFE9] text-[#454545]",
  cobalt: "border-[#606060]/25 bg-[#606060]/10 text-[#4d4d4d]",
  jade: "border-[#1B7F5C]/25 bg-[#1B7F5C]/10 text-[#146448]",
  amber: "border-[#B45309]/25 bg-[#B45309]/10 text-[#92400E]",
  crimson: "border-[#B91C1C]/25 bg-[#B91C1C]/10 text-[#991B1B]",
  obsidian: "border-[#F4F2ED]/20 bg-[#1a1a1a] text-[#dcdcdc]",
};

export interface StatusBadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
}

export function StatusBadge({ tone = "neutral", children, className = "" }: StatusBadgeProps) {
  return (
    <span
      data-status-label data-tone={tone}
      className={`status-label inline-flex shrink-0 whitespace-nowrap items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-medium tracking-[0.04em] uppercase ${TONE_MAP[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function toneForReviewStatus(
  status: "extracted" | "schema_checked" | "flagged" | "curator_reviewed",
): BadgeTone {
  switch (status) {
    case "curator_reviewed":
      return "jade";
    case "schema_checked":
      return "cobalt";
    case "flagged":
      return "amber";
    case "extracted":
    default:
      return "neutral";
  }
}

export function toneForPicoSource(source: "user" | "ai_extracted" | "uncertain"): BadgeTone {
  switch (source) {
    case "user":
      return "cobalt";
    case "ai_extracted":
      return "jade";
    case "uncertain":
      return "amber";
  }
}
