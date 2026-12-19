import { FOLIO_CHAPTERS } from "@/data/chapters";
export type PanelPlacement =
  | "bottom-left"
  | "middle-left"
  | "middle-right"
  | "compact-left-margin";

export type GlassVariant = "light-vellum" | "sheer-dark" | "deep-obsidian";

export type EntranceDirection = "up" | "from-left" | "from-right" | "down";

export interface CinematicChapterConfig {
  index: number;
  number: string;
  id: string;
  navTitle: string;
  chapterTitle: string;
  headline: string;
  supportingCopy: string;
  metadataTag: string;
  /** Real master video start/end timestamps (seconds out of 20.000s) */
  startSec: number;
  endSec: number;
  /** ScrollTrigger normalized progress window [enterStart, fullyVisible, startExit, fullyHidden] */
  envelope: [number, number, number, number];
  /** Representative plateau progress for chapter jump navigation */
  scrollWindow: [number, number];
  placement: PanelPlacement;
  glassVariant: GlassVariant;
  direction: EntranceDirection;
  posterSrc: string;
  posterAlt: string;
}

export const VIDEO_MEDIA_CONFIG = {
  durationSec: 20.0,
  desktopSrc: "/videos/impossible-archive/impossible-archive-4k.mp4",
  mobileSrc: "/videos/impossible-archive/impossible-archive-mobile.mp4",
  initialPoster: "/images/impossible-archive/poster-paper.webp",
  frame4kCount: 300,
  frame4kPattern: "/frames/impossible-archive-4k/frame_{index}.webp",
  /** Calm pinned ScrollTrigger travel (`+=650%`) slowing only the video frames while keeping normal scroll below. */
  pinTravelVh: 6.5,
  /** Scroll fraction where frame 300 (`20.00s`) completes, leaving `0.88..1.00` settled on the finished inscription. */
  videoCompleteAtScroll: 0.88,
} as const;

export function mapScrollToVideoProgress(scrollProgress: number): number {
  const clamped = Math.min(1, Math.max(0, scrollProgress));
  return Math.min(1, clamped / VIDEO_MEDIA_CONFIG.videoCompleteAtScroll);
}

export const OPENING_HERO_CONTENT = {
  primaryHeadline: "Research you can trace.",
  secondaryHeadline: "Results you can compare.",
  supportingText:
    "Explore LLM inference research with claims linked to their sources and experimental conditions.",
  eyebrow: "EvidenceLedger · LLM Inference Efficiency",
  /** Longer gentle scroll-out glide across 0.02..0.075 progress */
  fadeOutWindow: [0.02, 0.075] as [number, number],
} as const;

const CINEMATIC_CONTENT: Omit<CinematicChapterConfig, "number" | "chapterTitle">[] = [
  {
    index: 0,
    id: "chapter-paper",
    navTitle: "Paper",
    headline: "Every number starts with a paper.",
    supportingCopy:
      "A headline metric never tells the full story.",
    metadataTag: "Illustrative trace · Source span & unit",
    startSec: 1.0,
    endSec: 3.3,
    envelope: [0.055, 0.075, 0.15, 0.175],
    scrollWindow: [0.06, 0.165],
    placement: "middle-left",
    glassVariant: "light-vellum",
    direction: "up",
    posterSrc: "/images/impossible-archive/poster-paper.webp",
    posterAlt:
      "Macro view of unbleached cream cotton archival paper lifting gently to reveal dark depth underneath.",
  },
  {
    index: 1,
    id: "chapter-archive",
    navTitle: "Archive",
    headline: "Behind every metric is a system.",
    supportingCopy:
      "Model size, hardware, and workload shape every benchmark.",
    metadataTag: "70B / 8B · 8× H100 SXM · ISL/OSL profile",
    startSec: 3.7,
    endSec: 6.2,
    envelope: [0.165, 0.19, 0.275, 0.30],
    scrollWindow: [0.17, 0.29],
    placement: "middle-left",
    glassVariant: "sheer-dark",
    direction: "up",
    posterSrc: "/images/impossible-archive/poster-archive.webp",
    posterAlt:
      "Symmetrical honed dark basalt architectural corridor framing a sunlit stone arch ahead.",
  },
  {
    index: 2,
    id: "chapter-conditions",
    navTitle: "Conditions",
    headline: "Setup changes the result.",
    supportingCopy:
      "Precision, batch size, and sequence length decide what a number actually means.",
    metadataTag: "BF16 / FP8 · Continuous bs=16 vs. static bs=128",
    startSec: 6.5,
    endSec: 9.8,
    envelope: [0.29, 0.315, 0.44, 0.465],
    scrollWindow: [0.3, 0.455],
    placement: "middle-right",
    glassVariant: "sheer-dark",
    direction: "up",
    posterSrc: "/images/impossible-archive/poster-conditions.webp",
    posterAlt:
      "Reflective dark marble chamber filled overhead with suspended vertical metallic rods hovering above a spotlighted plinth.",
  },
  {
    index: 3,
    id: "chapter-comparison",
    navTitle: "Comparison",
    headline: "Compare like with like.",
    supportingCopy:
      "Fair comparisons require matching conditions and clear flags where setups differ.",
    metadataTag: "Matched conditions · Regime isolation",
    startSec: 10.1,
    endSec: 13.8,
    envelope: [0.455, 0.48, 0.61, 0.635],
    scrollWindow: [0.465, 0.625],
    placement: "middle-left",
    glassVariant: "sheer-dark",
    direction: "up",
    posterSrc: "/images/impossible-archive/poster-comparison.webp",
    posterAlt:
      "Camera rising above an illuminated marble plinth and pitching downward onto a basalt-framed archival sheet.",
  },
  {
    index: 4,
    id: "chapter-resolution",
    navTitle: "Resolution",
    headline: "Trace every claim back to its source.",
    supportingCopy:
      "Inspect the exact paper passage, reported metric, hardware setup, and review notes.",
    metadataTag: "Illustrative Table B · Audit notes",
    startSec: 14.1,
    endSec: 20.0,
    envelope: [0.625, 0.65, 0.94, 0.995],
    scrollWindow: [0.635, 1.0],
    placement: "middle-left",
    glassVariant: "deep-obsidian",
    direction: "down",
    posterSrc: "/images/impossible-archive/poster-resolution.webp",
    posterAlt:
      "Overhead view of textured cream archival paper inscribed in ink on a dark stone inspection table.",
  },
];

export const CINEMATIC_CHAPTERS = CINEMATIC_CONTENT.map((chapter) => {
  const entry = FOLIO_CHAPTERS.find((item) => item.id === chapter.id)!;
  return { ...chapter, number: entry.number, chapterTitle: `${entry.number} · ${entry.title}` };
});

export const CLOSING_CONTENT = {
  brandLine: "Your Questions. Your Research. Your Evidence.",
  supportingBrand: "Research you can trace. Results you can compare.",
  primaryCta: "Explore EvidenceLedger",
  secondaryCta: "Discover how it works",
} as const;
