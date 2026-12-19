import { useEffect, useRef } from "react";
import { ArrowDownRight, ArrowRight } from "@/components/icons";
import { LiquidGlassPanel } from "@/components/cinema/LiquidGlassPanel";
import {
  CINEMATIC_CHAPTERS,
  OPENING_HERO_CONTENT,
  type CinematicChapterConfig,
} from "@/data/cinematicScenes";

interface SceneTextOverlayProps {
  initialProgressRef: React.MutableRefObject<number>;
  subscribeProgress: (listener: (progress: number) => void) => () => void;
  stageRef: React.RefObject<HTMLElement | null>;
  onStartJourney: () => void;
  onExploreLedger: () => void;
}

const PLACEMENT_CLASSES: Record<CinematicChapterConfig["placement"], string> = {
  "bottom-left": "inset-x-4 bottom-6 sm:inset-x-8 sm:bottom-10 lg:right-auto lg:left-12",
  "middle-left":
    "inset-x-4 bottom-6 sm:inset-x-8 sm:bottom-10 lg:inset-x-auto lg:top-1/2 lg:bottom-auto lg:left-12 lg:-translate-y-1/2",
  "middle-right":
    "inset-x-4 bottom-6 sm:inset-x-8 sm:bottom-10 lg:inset-x-auto lg:top-1/2 lg:right-14 lg:bottom-auto lg:-translate-y-1/2 xl:right-20",
  "compact-left-margin": "inset-x-4 bottom-6 sm:inset-x-8 sm:bottom-8 lg:right-auto lg:left-8",
};

function smootherstep(edge0: number, edge1: number, x: number): number {
  const span = Math.max(0.0001, edge1 - edge0);
  const t = Math.min(1, Math.max(0, (x - edge0) / span));
  return t * t * t * (t * (t * 6 - 15) + 10);
}

/**
 * Direct-DOM 60/120fps quintic (`smootherstep`) typography & Frosted Glass compositor.
 * Gives every chapter a buttery slow-in / slow-out glide with ZERO React re-renders.
 */
export function SceneTextOverlay({
  initialProgressRef,
  subscribeProgress,
  stageRef,
  onStartJourney,
  onExploreLedger,
}: SceneTextOverlayProps) {
  const heroWrapRef = useRef<HTMLDivElement>(null);
  const ctaWrapRef = useRef<HTMLDivElement>(null);
  const chapterOuterRefs = useRef<(HTMLDivElement | null)[]>([]);
  const chapterInnerRefs = useRef<(HTMLDivElement | null)[]>([]);

  useEffect(() => {
    const applyOverlays = (progress: number) => {
      // 1. Opening Masthead (kept warm in compositor so rapid crossings never re-allocate GPU blur)
      const heroEl = heroWrapRef.current;
      if (heroEl) {
        const [heroOutStart, heroOutEnd] = OPENING_HERO_CONTENT.fadeOutWindow;
        const heroExit = smootherstep(heroOutStart, heroOutEnd, progress);
        const heroOpacity = Math.max(0, 1 - heroExit);
        const heroTy = -heroExit * 34;
        const heroScale = 1 - heroExit * 0.032;
        heroEl.style.opacity = heroOpacity.toFixed(4);
        heroEl.style.visibility = heroOpacity <= 0.005 ? "hidden" : "visible";
        heroEl.style.transform = `translate3d(0, ${heroTy.toFixed(1)}px, 0) scale(${heroScale.toFixed(4)})`;
        heroEl.style.pointerEvents = heroOpacity > 0.45 ? "auto" : "none";
        heroEl.inert = heroOpacity <= 0.45;
        heroEl.setAttribute("aria-hidden", heroOpacity <= 0.02 ? "true" : "false");
      }

      // 2. Chapters 01–05 (quintic ease-in + quintic ease-out directional glide, zero visibility/display toggles)
      CINEMATIC_CHAPTERS.forEach((chapter, idx) => {
        const outerEl = chapterOuterRefs.current[idx];
        const innerEl = chapterInnerRefs.current[idx];
        if (!outerEl || !innerEl) return;

        const [in0, in1, out0, out1] = chapter.envelope;
        const enter = smootherstep(in0, in1, progress);
        const exitPhase = progress >= out0 ? smootherstep(out0, out1, progress) : 0;
        const exit = 1 - exitPhase;
        const opacity = enter * exit;

        const enterOffset = (1 - enter) * 24;
        const exitOffset = exitPhase * 18;

        let tx = 0;
        let ty = 0;
        if (chapter.direction === "from-left") {
          tx = -enterOffset - exitOffset * 0.65;
        } else if (chapter.direction === "from-right") {
          tx = enterOffset + exitOffset * 0.65;
        } else if (chapter.direction === "down") {
          ty = -enterOffset - exitOffset;
        } else {
          ty = enterOffset - exitOffset;
        }

        const scale = 1;

        outerEl.style.opacity = opacity.toFixed(4);
        outerEl.style.visibility = opacity <= 0.005 ? "hidden" : "visible";
        outerEl.style.pointerEvents = opacity > 0.55 ? "auto" : "none";
        outerEl.inert = opacity <= 0.55;
        outerEl.setAttribute("aria-hidden", opacity <= 0.005 ? "true" : "false");
        innerEl.style.transform = `translate3d(${tx.toFixed(1)}px, ${ty.toFixed(1)}px, 0) scale(${scale.toFixed(4)})`;
      });

      // 3. Final Matched Results CTA
      const ctaEl = ctaWrapRef.current;
      if (ctaEl) {
        const ctaIn = smootherstep(0.81, 0.88, progress);
        const ctaOut = 1 - smootherstep(0.96, 1.0, progress);
        const ctaOpacity = ctaIn * ctaOut;
        ctaEl.style.opacity = ctaOpacity.toFixed(4);
        ctaEl.style.visibility = ctaOpacity <= 0.005 ? "hidden" : "visible";
        ctaEl.style.transform = `translate3d(0, ${((1 - ctaIn) * 20 - (1 - ctaOut) * 14).toFixed(1)}px, 0) scale(${(0.97 + 0.03 * ctaOpacity).toFixed(4)})`;
        ctaEl.style.pointerEvents = ctaOpacity > 0.45 ? "auto" : "none";
        ctaEl.inert = ctaOpacity <= 0.45;
      }
    };

    applyOverlays(initialProgressRef.current);
    return subscribeProgress(applyOverlays);
  }, [initialProgressRef, subscribeProgress]);

  return (
    <div className="pointer-events-none absolute inset-0 z-20">
      {/* Opening Masthead (light-vellum glass harmonized cleanly over cotton paper) */}
      <div
        ref={heroWrapRef}
        className="folio-container flex h-full flex-col justify-center pt-20 pb-8 sm:pb-14 will-change-transform"
      >
        <div className="studio-masthead liquid-glass-light-vellum max-w-[630px] p-5 sm:p-8 lg:p-10">
          <div className="mb-3 flex items-center gap-2.5 font-mono text-[10px] tracking-[0.14em] text-[#4d4d4d] uppercase sm:text-[11px]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#606060]" aria-hidden="true" />
            <span>{OPENING_HERO_CONTENT.eyebrow}</span>
          </div>

          <h1
            id="cinema-hero-heading"
            className="font-serif text-[clamp(2.2rem,4.5vw,4.3rem)] leading-[1.03] font-normal tracking-[-0.035em] text-[#131313]"
          >
            <span className="block">{OPENING_HERO_CONTENT.primaryHeadline}</span>
            <span className="mt-1 block text-[#606060]">
              {OPENING_HERO_CONTENT.secondaryHeadline}
            </span>
          </h1>

          <p className="mt-3 max-w-xl font-sans text-sm leading-relaxed text-[#282828] sm:mt-4 sm:text-base">
            {OPENING_HERO_CONTENT.supportingText}
          </p>

          <div className="mt-5 flex flex-wrap items-center gap-3 sm:mt-6 sm:gap-3.5">
            <button
              type="button"
              data-magnetic
              onClick={onExploreLedger}
              className="group inline-flex min-h-[46px] items-center gap-2.5 rounded-full bg-[#131313] px-5 font-sans text-sm font-medium text-[#F6F4EF] transition-colors hover:bg-[#4d4d4d] sm:min-h-[48px] sm:px-6"
            >
              <span>Try a sample</span>
              <ArrowDownRight
                className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-0.5 group-hover:translate-y-0.5"
                aria-hidden="true"
              />
            </button>

            <button
              type="button"
              onClick={onStartJourney}
              className="inline-flex min-h-[46px] items-center gap-2 rounded-full border border-[#131313]/20 bg-white/45 px-5 font-sans text-sm font-medium text-[#131313] backdrop-blur-md transition-colors hover:border-[#4d4d4d] hover:text-[#4d4d4d] sm:min-h-[48px]"
            >
              <span>Explore the film</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      </div>

      {/* Continuous Scroll-Interpolated Chapters 01–05 */}
      {CINEMATIC_CHAPTERS.map((chapter, idx) => (
        <div
          key={chapter.id}
          ref={(el) => {
            chapterOuterRefs.current[idx] = el;
          }}
          aria-hidden="true"
          className={`absolute ${PLACEMENT_CLASSES[chapter.placement]} will-change-[opacity]`}
          style={{ opacity: 0, visibility: "hidden", pointerEvents: "none" }}
        >
          <div
            ref={(el) => {
              chapterInnerRefs.current[idx] = el;
            }}
            className="will-change-transform"
          >
            <LiquidGlassPanel chapter={chapter} hostRef={stageRef} />
          </div>
        </div>
      ))}

      {/* Closing Action Pill Entering When Fountain Pen Finishes Inscription */}
      <div
        ref={ctaWrapRef}
        className="absolute top-20 right-4 z-30 will-change-transform sm:top-auto sm:right-8 sm:bottom-8"
        style={{ opacity: 0, visibility: "hidden", pointerEvents: "none" }}
      >
        <button
          type="button"
          onClick={onExploreLedger}
          className="group inline-flex min-h-[44px] items-center gap-2.5 rounded-full bg-[#F6F4EF] px-5 font-sans text-xs font-medium text-[#0b0b0b] shadow-xl transition-colors hover:bg-[#9c9c9c] sm:min-h-[48px] sm:px-6 sm:text-sm"
        >
          <span>Explore Matched Results</span>
          <ArrowDownRight
            className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-0.5 group-hover:translate-y-0.5"
            aria-hidden="true"
          />
        </button>
      </div>

      {/* Accessible Screen-Reader Summary */}
      <div className="sr-only">
        {CINEMATIC_CHAPTERS.map((c) => (
          <div key={c.id}>
            <h3>{c.headline}</h3>
            <p>{c.supportingCopy}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
