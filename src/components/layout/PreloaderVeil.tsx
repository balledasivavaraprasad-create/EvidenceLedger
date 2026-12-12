import { useRef, useState } from "react";
import { gsap, useGSAP } from "@/motion/register";

interface PreloaderVeilProps {
  onComplete?: () => void;
}

export function PreloaderVeil({ onComplete }: PreloaderVeilProps) {
  const reducedMotionOnInit =
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const [dismissed, setDismissed] = useState(reducedMotionOnInit);
  const veilRef = useRef<HTMLDivElement>(null);
  const counterRef = useRef<HTMLSpanElement>(null);
  const barRef = useRef<HTMLDivElement>(null);
  const labelRef = useRef<HTMLDivElement>(null);

  useGSAP(
    () => {
      if (
        dismissed ||
        !veilRef.current ||
        !labelRef.current ||
        !counterRef.current ||
        !barRef.current
      ) {
        return;
      }

      const mm = gsap.matchMedia();
      mm.add("(prefers-reduced-motion: reduce)", () => {
        setDismissed(true);
        onComplete?.();
      });

      mm.add("(prefers-reduced-motion: no-preference)", () => {
        if (!labelRef.current || !barRef.current || !veilRef.current) return;
        const progress = { value: 0 };
        const tl = gsap.timeline({
          onComplete: () => {
            setDismissed(true);
            onComplete?.();
          },
        });

        tl.fromTo(
          labelRef.current,
          { autoAlpha: 0, y: 10 },
          { autoAlpha: 1, y: 0, duration: 0.22, ease: "power2.out" },
          0,
        )
          .to(
            progress,
            {
              value: 100,
              duration: 0.48,
              ease: "power2.inOut",
              onUpdate: () => {
                if (counterRef.current) {
                  counterRef.current.textContent = String(Math.round(progress.value)).padStart(
                    3,
                    "0",
                  );
                }
              },
            },
            0.04,
          )
          .fromTo(
            barRef.current,
            { scaleX: 0 },
            { scaleX: 1, duration: 0.48, ease: "power2.inOut", transformOrigin: "left center" },
            0.04,
          )
          .to(
            [labelRef.current, counterRef.current].filter(Boolean),
            {
              autoAlpha: 0,
              y: -8,
              duration: 0.2,
              ease: "power2.in",
            },
            0.52,
          )
          .to(
            veilRef.current,
            {
              clipPath: "inset(0% 0% 100% 0%)",
              duration: 0.56,
              ease: "power4.inOut",
            },
            0.56,
          );
      });
    },
    { dependencies: [dismissed] },
  );

  if (dismissed) {
    return null;
  }

  return (
    <div
      ref={veilRef}
      aria-hidden="true"
      className="fixed inset-0 z-[var(--z-preloader)] flex flex-col justify-between bg-[#080B12] px-[var(--space-gutter)] py-8 text-[#F4F2ED]"
      style={{ clipPath: "inset(0% 0% 0% 0%)" }}
    >
      <div className="flex items-center justify-between font-mono text-xs tracking-[0.16em] text-[#9AA5B8] uppercase">
        <span>EvidenceLedger</span>
        <span>LLM Inference Provenance</span>
      </div>

      <div ref={labelRef} className="mx-auto w-full max-w-md space-y-4">
        <div className="flex items-baseline justify-between font-mono">
          <span className="text-xs tracking-[0.18em] text-[#9AA5B8] uppercase">
            Calibrating Folio
          </span>
          <span
            ref={counterRef}
            className="tabular-nums text-2xl font-medium tracking-tight text-[#F4F2ED]"
          >
            000
          </span>
        </div>
        <div className="h-[1px] w-full overflow-hidden bg-white/12">
          <div
            ref={barRef}
            className="h-full w-full bg-[#3B82F6]"
            style={{ transform: "scaleX(0)" }}
          />
        </div>
      </div>

      <div className="flex items-center justify-between font-mono text-[11px] text-[#9AA5B8]/75">
        <span>TRACEABLE BENCHMARKS</span>
        <span>REV 04 · ILLUSTRATIVE DEMO</span>
      </div>
    </div>
  );
}
