export interface FolioChapter {
  number: string;
  id: string;
  href: string;
  title: string;
  navLabel: string;
  theme: "dark" | "light";
  summary: string;
}

const CHAPTER_CONTENT: Omit<FolioChapter, "number">[] = [
  {
    id: "chapter-paper",
    href: "#chapter-paper",
    title: "The Paper",
    navLabel: "Paper",
    theme: "dark",
    summary: "Start with the original source.",
  },
  {
    id: "chapter-archive",
    href: "#chapter-archive",
    title: "The Archive",
    navLabel: "Archive",
    theme: "dark",
    summary: "Understand the system behind the metric.",
  },
  {
    id: "chapter-conditions",
    href: "#chapter-conditions",
    title: "The Conditions",
    navLabel: "Conditions",
    theme: "dark",
    summary: "Read the experimental conditions.",
  },
  {
    id: "chapter-comparison",
    href: "#chapter-comparison",
    title: "The Comparison",
    navLabel: "Compare",
    theme: "dark",
    summary: "Compare compatible measurements.",
  },
  {
    id: "chapter-resolution",
    href: "#chapter-resolution",
    title: "The Resolution",
    navLabel: "Evidence",
    theme: "dark",
    summary: "Follow the evidence trail.",
  },
  {
    id: "proof-specimen",
    href: "#proof-specimen",
    title: "Source inspection",
    navLabel: "Source",
    theme: "light",
    summary: "Reveal the passage behind a claim.",
  },
  {
    id: "comparability",
    href: "#comparability",
    title: "Interactive Results",
    navLabel: "Frontier",
    theme: "light",
    summary: "Explore condition-matched results.",
  },
  {
    id: "methodology",
    href: "#methodology",
    title: "Trust & Methodology",
    navLabel: "Boundaries",
    theme: "dark",
    summary: "Know what was checked—and what was not.",
  },
  {
    id: "invitation",
    href: "#invitation",
    title: "Your Evidence",
    navLabel: "Explore",
    theme: "dark",
    summary: "Begin your own research.",
  },
];

export const FOLIO_CHAPTERS: FolioChapter[] = CHAPTER_CONTENT.map((chapter, index) => {
  const number = String(index + 1).padStart(2, "0");
  return { ...chapter, number, navLabel: `${number} · ${chapter.navLabel}` };
});
