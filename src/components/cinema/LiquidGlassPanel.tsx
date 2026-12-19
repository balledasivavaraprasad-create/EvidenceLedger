import { useEffect, useRef } from "react";
import { CINEMATIC_CHAPTERS, type CinematicChapterConfig } from "@/data/cinematicScenes";
import { attachPointerDamping } from "@/motion/cinemaMotion";

interface LiquidGlassPanelProps {
  chapter: CinematicChapterConfig;
  hostRef?: React.RefObject<HTMLElement | null>;
}

const VARIANT_CLASS: Record<CinematicChapterConfig["glassVariant"], string> = {
  "light-vellum": "liquid-glass-light-vellum",
  "sheer-dark": "liquid-glass-sheer-dark",
  "deep-obsidian": "liquid-glass-deep-obsidian",
};

/**
 * Refined Apple Liquid Glass narrative panel adapting ink and optical blur
 * between bright cream parchment scenes (`light-vellum`) and dark stone scenes (`sheer-dark`).
 */
export function LiquidGlassPanel({ chapter, hostRef }: LiquidGlassPanelProps) {
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (typeof window !== "undefined" && window.matchMedia("(pointer: coarse)").matches) {
      return;
    }
    const host = hostRef?.current;
    const panel = panelRef.current;
    if (!host || !panel) return;
    return attachPointerDamping(host, panel, 4, 3);
  }, [hostRef]);

  const isLightSurface = chapter.glassVariant === "light-vellum";
  const widthClass =
    chapter.placement === "compact-left-margin"
      ? "sm:max-w-[360px] lg:max-w-[335px] xl:max-w-[360px]"
      : "sm:max-w-[440px] lg:max-w-[420px] xl:max-w-[450px]";

  return (
    <aside
      ref={panelRef}
      aria-label={chapter.chapterTitle}
      className={`${VARIANT_CLASS[chapter.glassVariant]} w-full ${widthClass} p-4 sm:p-6 lg:p-7`}
    >
      <div
        className={`mb-3 flex items-center justify-between gap-3 border-b pb-2.5 font-mono text-[11px] tracking-[0.14em] uppercase ${
          isLightSurface ? "border-[#131313]/12" : "border-white/12"
        }`}
      >
        <span
          className={`flex items-center gap-2 ${
            isLightSurface ? "text-[#4d4d4d]" : "text-[#9c9c9c]"
          }`}
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${
              isLightSurface ? "bg-[#4d4d4d]" : "bg-[#9c9c9c]"
            }`}
            aria-hidden="true"
          />
          <span>{chapter.chapterTitle}</span>
        </span>
        <span className={isLightSurface ? "text-[#535353]" : "text-[#adadad]"}>
          {chapter.number} / {String(CINEMATIC_CHAPTERS.length).padStart(2, "0")}
        </span>
      </div>

      <h2
        id={`film-heading-${chapter.id}`}
        className={`font-sans text-[clamp(1.45rem,2.3vw,2.05rem)] leading-[1.12] font-semibold tracking-[-0.03em] ${
          isLightSurface ? "text-[#131313]" : "text-[#fafafa]"
        }`}
      >
        {chapter.headline}
      </h2>

      <p
        className={`mt-3 font-sans text-sm leading-relaxed sm:text-[15px] ${
          isLightSurface ? "text-[#282828]" : "text-[#e7e7e7]"
        }`}
      >
        {chapter.supportingCopy}
      </p>

      <div
        className={`mt-4 border-t pt-3 font-mono text-[11px] tracking-[0.03em] ${
          isLightSurface
            ? "border-[#131313]/12 text-[#535353]"
            : "border-white/14 text-[#d4d4d4]"
        }`}
      >
        {chapter.metadataTag}
      </div>
    </aside>
  );
}
