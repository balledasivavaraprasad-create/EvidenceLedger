import { FOLIO_CHAPTERS } from "@/data/chapters";
import { useRef } from "react";
import { Check, ShieldAlert } from "@/components/icons";
import { VERIFICATION_BOUNDARIES } from "@/data/landingData";
import { useRevealHeading } from "@/motion/useChapterMotion";

/**
 * Chapter 07 — Trust and Methodology: explicit empirical boundaries without overclaiming.
 */
export function MethodologySection() {
  const sectionRef = useRef<HTMLElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);

  useRevealHeading(sectionRef, headingRef);

  return (
    <section
      id="methodology"
      ref={sectionRef}
      aria-labelledby="methodology-heading"
      className="relative bg-[#131313] py-24 text-[#F4F2ED] sm:py-32"
    >
      <div className="folio-container space-y-12">
        <div className="space-y-4 border-b border-white/12 pb-10">
          <span className="block font-mono text-xs tracking-[0.14em] text-[#9c9c9c] uppercase">
            {FOLIO_CHAPTERS.find((chapter) => chapter.id === "methodology")?.number} · Trust &amp; Methodology
          </span>
          <h2
            id="methodology-heading"
            ref={headingRef}
            className="max-w-3xl font-sans text-[clamp(1.9rem,3.8vw,3.15rem)] leading-[1.08] font-semibold tracking-[-0.03em]"
          >
            Clear provenance. Honest boundaries.
          </h2>
          <p className="max-w-2xl font-sans text-sm leading-relaxed text-[#a4a4a4] sm:text-base">
            Structured extraction makes experimental assumptions inspectable—without claiming that provenance metadata automatically certifies hardware benchmarks or paper claims.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-10 md:grid-cols-2 md:gap-14">
          <div className="space-y-5 border-t border-[#10B981]/45 pt-6">
            <div className="font-mono text-xs tracking-[0.12em] text-[#10B981] uppercase">
              What EvidenceLedger Verifies
            </div>
            <ul className="space-y-4 font-sans text-sm leading-relaxed text-[#cfcfcf] sm:text-base">
              {VERIFICATION_BOUNDARIES.verifies.map((item) => (
                <li key={item} className="flex items-start gap-3">
                  <Check className="mt-1 h-4 w-4 shrink-0 text-[#10B981]" aria-hidden="true" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="space-y-5 border-t border-[#F59E0B]/45 pt-6">
            <div className="font-mono text-xs tracking-[0.12em] text-[#F59E0B] uppercase">
              What We Never Claim
            </div>
            <ul className="space-y-4 font-sans text-sm leading-relaxed text-[#cfcfcf] sm:text-base">
              {VERIFICATION_BOUNDARIES.boundaries.map((item) => (
                <li key={item} className="flex items-start gap-3">
                  <ShieldAlert
                    className="mt-1 h-4 w-4 shrink-0 text-[#F59E0B]"
                    aria-hidden="true"
                  />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}
