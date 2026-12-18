import { LiquidGlassPanel } from "@/components/cinema/LiquidGlassPanel";
import { CINEMATIC_CHAPTERS, OPENING_HERO_CONTENT } from "@/data/cinematicScenes";
import { ArrowRight } from "@/components/icons";

interface VideoFallbackProps {
  onExploreResults: () => void;
  onDiscoverHow: () => void;
}

/**
 * Clean non-animated static plate flow rendered automatically under
 * `prefers-reduced-motion: reduce` so 100% of narrative copy and poster
 * photography remain accessible without scroll-scrubbing.
 */
export function VideoFallback({
  onExploreResults,
  onDiscoverHow,
}: VideoFallbackProps) {
  return (
    <div className="bg-[#0b0b0b] pt-28 pb-16 text-[#F4F2ED] sm:pt-32">
      <div className="folio-container mb-14 space-y-5 border-b border-white/12 pb-12">
        <span className="block font-mono text-xs tracking-[0.14em] text-[#9c9c9c] uppercase">
          {OPENING_HERO_CONTENT.eyebrow}
        </span>
        <h1
          id="cinema-hero-heading"
          className="max-w-3xl font-sans text-[clamp(2rem,4.5vw,3.5rem)] leading-[1.04] font-semibold tracking-[-0.035em]"
        >
          <span className="block text-[#F4F2ED]">{OPENING_HERO_CONTENT.primaryHeadline}</span>
          <span className="mt-1.5 block text-[#9c9c9c]">
            {OPENING_HERO_CONTENT.secondaryHeadline}
          </span>
        </h1>
        <p className="max-w-2xl font-sans text-base leading-relaxed text-[#dedede]">
          {OPENING_HERO_CONTENT.supportingText}
        </p>
        <div className="flex flex-wrap gap-3 pt-2">
          <button
            type="button"
            onClick={onExploreResults}
            className="inline-flex min-h-[48px] items-center gap-2 rounded-full bg-[#606060] px-6 font-sans text-sm font-semibold text-[#F4F2ED] hover:bg-[#7b7b7b]"
          >
            <span>Explore EvidenceLedger</span>
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={onDiscoverHow}
            className="liquid-glass-pill inline-flex min-h-[48px] items-center rounded-full px-5 font-sans text-sm text-[#F4F2ED]"
          >
            <span>Discover how it works</span>
          </button>
        </div>
      </div>

      <div className="folio-container space-y-16">
        {CINEMATIC_CHAPTERS.map((chapter) => (
          <article
            key={chapter.id}
            id={chapter.id}
            className="grid grid-cols-1 items-center gap-8 lg:grid-cols-12"
          >
            <div className="overflow-hidden rounded-2xl border border-white/12 bg-[#161616] lg:col-span-7">
              <img
                src={chapter.posterSrc}
                alt={chapter.posterAlt}
                className="aspect-video w-full object-cover object-center"
              />
            </div>
            <div className="lg:col-span-5">
              <LiquidGlassPanel chapter={chapter} />
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
