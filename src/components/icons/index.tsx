import { createLucideIcon } from "lucide-react";
export * from "lucide-react";

// Original EvidenceLedger symbols. All use a 24-unit grid and the primary
// family's round caps and joins. Geometry stays legible at 16–24 CSS pixels.
export const ClaimEvidence = createLucideIcon("ClaimEvidence", [
  ["path", { d: "M3 4h7v9H3zM14 11h7v9h-7zM6 7h1M17 14h1M6 10h1M17 17h1M10 8h4v8", key: "claim" }],
]);
export const Provenance = createLucideIcon("Provenance", [
  ["path", { d: "M5 3h10l4 4v14H5zM15 3v5h4M8 12h8M8 16h4", key: "source" }],
  ["circle", { cx: "15", cy: "17", r: "2", key: "anchor" }],
]);
export const EvidenceVerified = createLucideIcon("EvidenceVerified", [
  ["path", { d: "M5 3h10l4 4v14H5zM15 3v5h4M8 14l3 3 5-6", key: "verified" }],
]);
export const HybridRetrieval = createLucideIcon("HybridRetrieval", [
  ["path", { d: "M3 5h5l4 7-4 7H3M3 8h3M3 16h3M12 12h5M17 9l3 3-3 3", key: "merge" }],
]);
export const ResearchOrchestration = createLucideIcon("ResearchOrchestration", [
  ["rect", { x: "9", y: "9", width: "6", height: "6", rx: "1", key: "core" }],
  ["path", { d: "M12 3v6M3 12h6M15 12h6M12 15v6M9 3h6M3 9v6M21 9v6M9 21h6", key: "paths" }],
]);
export const ContextMemory = createLucideIcon("ContextMemory", [
  ["path", { d: "M6 3h12v18l-6-4-6 4zM9 7h6M9 11h4", key: "memory" }],
]);
export const QuickResearch = createLucideIcon("QuickResearch", [
  ["path", { d: "M5 5h7M5 10h5M5 15h4M14 4l5 7h-5l3 9", key: "quick" }],
]);
export const DeepResearch = createLucideIcon("DeepResearch", [
  ["path", { d: "M5 4h10v5M5 4v15h5M8 7h4M8 11h2", key: "page" }],
  ["circle", { cx: "15", cy: "15", r: "4", key: "lens" }],
  ["path", { d: "m18 18 3 3", key: "handle" }],
]);
export const ResearchComparison = createLucideIcon("ResearchComparison", [
  ["path", { d: "M4 4h6v16H4zM14 4h6v16h-6zM7 8v4M17 8v8M10 12h4", key: "compare" }],
]);
export const Traceability = createLucideIcon("Traceability", [
  ["circle", { cx: "5", cy: "5", r: "2", key: "start" }],
  ["circle", { cx: "19", cy: "19", r: "2", key: "end" }],
  ["path", { d: "M5 7v10h7V7h7v10M9 17l3 3 3-3", key: "trace" }],
]);

// Domain aliases let existing callers adopt the same semantic symbols.
export { ContextMemory as Brain, ResearchComparison as GitCompare,
  DeepResearch as FileSearch, HybridRetrieval as Network,
  ResearchOrchestration as Workflow };
