export interface FolioChapter {
  number: string;
  id: string;
  href: string;
  title: string;
  navLabel: string;
  theme: "dark" | "light";
  summary: string;
}

export const FOLIO_CHAPTERS: FolioChapter[] = [
  {
    number: "01",
    id: "chapter-paper",
    href: "#chapter-paper",
    title: "The Paper",
    navLabel: "01 · Paper",
    theme: "dark",
    summary: "Every reported inference finding begins in an accountable paper coordinate.",
  },
  {
    number: "02",
    id: "chapter-archive",
    href: "#chapter-archive",
    title: "The Archive",
    navLabel: "02 · Archive",
    theme: "dark",
    summary: "Models, hardware, and workloads shape the measurements researchers observe.",
  },
  {
    number: "03",
    id: "chapter-conditions",
    href: "#chapter-conditions",
    title: "The Conditions",
    navLabel: "03 · Conditions",
    theme: "dark",
    summary: "Precision, batch size, and sequence length alter what a metric means.",
  },
  {
    number: "04",
    id: "chapter-comparison",
    href: "#chapter-comparison",
    title: "The Comparison",
    navLabel: "04 · Compare",
    theme: "dark",
    summary: "Meaningful comparisons require compatible execution regimes.",
  },
  {
    number: "05",
    id: "chapter-resolution",
    href: "#chapter-resolution",
    title: "The Resolution",
    navLabel: "05 · Evidence",
    theme: "dark",
    summary: "Trace every measurement back to its source, setup, and review log.",
  },
  {
    number: "06",
    id: "proof-specimen",
    href: "#proof-specimen",
    title: "Source inspection",
    navLabel: "06 · Source",
    theme: "light",
    summary: "Inspect a source summary and its research context.",
  },
  {
    number: "07",
    id: "comparability",
    href: "#comparability",
    title: "Interactive Results",
    navLabel: "06 · Frontier",
    theme: "light",
    summary: "Explore condition-matched LLM inference efficiency runs cleanly.",
  },
  {
    number: "08",
    id: "methodology",
    href: "#methodology",
    title: "Trust & Methodology",
    navLabel: "07 · Boundaries",
    theme: "dark",
    summary: "Explicit disclosure boundaries between verification and raw re-execution.",
  },
  {
    number: "09",
    id: "invitation",
    href: "#invitation",
    title: "Your Evidence",
    navLabel: "08 · Explore",
    theme: "dark",
    summary: "Your Questions. Your Research. Your Evidence.",
  },
];
