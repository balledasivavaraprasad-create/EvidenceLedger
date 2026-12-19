import { FOLIO_CHAPTERS } from "@/data/chapters";
import { useRef } from "react";
import { ArrowRight, ArrowUpRight } from "@/components/icons";
import { Link } from "react-router-dom";
import { CLOSING_CONTENT, VIDEO_MEDIA_CONFIG } from "@/data/cinematicScenes";
import { useOptionalAuth } from "@/lib/auth/AuthContext";
import { gsap, useGSAP } from "@/motion/register";

interface FinalCTAProps {
  onExploreLedger: () => void;
  onDiscoverHow: () => void;
}

/**
 * Chapter 08 — Closing Statement & Interactive Entry uniting the film's
 * handwritten inscription philosophy with EvidenceLedger's product identity.
 */
export function FinalCTA({ onExploreLedger, onDiscoverHow }: FinalCTAProps) {
  const sectionRef = useRef<HTMLElement>(null);
  const ctaRef = useRef<HTMLButtonElement>(null);
  const auth = useOptionalAuth();
  const isAuthenticated = auth?.status === "authenticated";

  useGSAP(
    () => {
      const mm = gsap.matchMedia();
      mm.add("(pointer: fine) and (prefers-reduced-motion: no-preference)", () => {
        const el = ctaRef.current;
        if (!el) return;
        const xTo = gsap.quickTo(el, "x", { duration: 0.35, ease: "power3.out" });
        const yTo = gsap.quickTo(el, "y", { duration: 0.35, ease: "power3.out" });
        const onMove = (e: PointerEvent) => {
          const r = el.getBoundingClientRect();
          xTo(gsap.utils.clamp(-8, 8, (e.clientX - (r.left + r.width / 2)) * 0.16));
          yTo(gsap.utils.clamp(-5, 5, (e.clientY - (r.top + r.height / 2)) * 0.16));
        };
        const onLeave = () => {
          xTo(0);
          yTo(0);
        };
        el.addEventListener("pointermove", onMove);
        el.addEventListener("pointerleave", onLeave);
        return () => {
          el.removeEventListener("pointermove", onMove);
          el.removeEventListener("pointerleave", onLeave);
        };
      });
    },
    { scope: sectionRef },
  );

  return (
    <section
      id="invitation"
      ref={sectionRef}
      aria-labelledby="invitation-heading"
      className="relative overflow-hidden bg-[#0b0b0b] py-24 text-[#F4F2ED] sm:py-32"
    >
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 opacity-18">
        <img
          src="/images/impossible-archive/poster-resolution.webp"
          alt=""
          loading="lazy"
          className="h-full w-full object-cover object-center"
        />
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(180deg, rgba(8,11,18,0.96) 0%, rgba(8,11,18,0.72) 50%, rgba(8,11,18,0.98) 100%)",
          }}
        />
      </div>

      <div className="folio-container relative z-10 space-y-14">
        <div className="flex flex-col items-start justify-between gap-10 border-t border-white/14 pt-12 lg:flex-row lg:items-end">
          <div className="space-y-4">
            <span className="block font-mono text-xs tracking-[0.14em] text-[#9c9c9c] uppercase">
              {FOLIO_CHAPTERS.find((chapter) => chapter.id === "invitation")?.number} · EvidenceLedger
            </span>
            <h2
              id="invitation-heading"
              className="max-w-3xl font-sans text-[clamp(2rem,4vw,3.35rem)] leading-[1.06] font-semibold tracking-[-0.035em]"
            >
              {CLOSING_CONTENT.brandLine}
            </h2>
            <p className="max-w-xl font-sans text-base leading-relaxed text-[#dedede] sm:text-lg">
              {CLOSING_CONTENT.supportingBrand}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <button
              ref={ctaRef}
              type="button"
              onClick={onExploreLedger}
              className="group inline-flex min-h-[54px] items-center gap-3 rounded-full bg-[#606060] px-7 font-sans text-sm font-semibold text-[#F4F2ED] transition-colors hover:bg-[#7b7b7b]"
            >
              <span>{isAuthenticated ? "Open Research Workspace" : CLOSING_CONTENT.primaryCta}</span>
              <ArrowRight
                className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-1"
                aria-hidden="true"
              />
            </button>

            <button
              type="button"
              onClick={onDiscoverHow}
              className="liquid-glass-pill inline-flex min-h-[54px] items-center gap-2 rounded-full px-5 font-mono text-xs tracking-[0.08em] text-[#F4F2ED] uppercase transition-colors hover:border-[#9c9c9c]"
            >
              <span>{CLOSING_CONTENT.secondaryCta}</span>
              <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </button>

            {!isAuthenticated ? (
              <Link
                to="/auth/sign-in"
                className="inline-flex min-h-[54px] items-center px-3 font-sans text-sm font-medium text-[#dedede] underline-offset-4 hover:text-white hover:underline"
              >
                Already registered? Sign in →
              </Link>
            ) : null}
          </div>
        </div>

        <footer className="flex flex-wrap items-center justify-between gap-4 border-t border-white/10 pt-6 font-mono text-xs text-[#a4a4a4]">
          <span>EvidenceLedger — LLM Inference Efficiency</span>
          <span>
            Master sequence: {VIDEO_MEDIA_CONFIG.durationSec.toFixed(0)}s · All benchmark examples labelled illustrative
          </span>
        </footer>
      </div>
    </section>
  );
}
