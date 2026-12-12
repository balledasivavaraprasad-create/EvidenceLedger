import type { RefObject } from "react";
import { gsap, useGSAP } from "@/motion/register";
import { DURATION, EASE, MOTION_MEDIA } from "@/motion/tokens";

/**
 * Smooth ScrollTrigger reveal for chapter headings (`h2`), firing once on scroll entry
 * with immediate visibility under reduced motion and clean teardown.
 */
export function useRevealHeading(
  scopeRef: RefObject<HTMLElement | null>,
  headingRef: RefObject<HTMLHeadingElement | null>
): void {
  useGSAP(
    () => {
      const heading = headingRef.current;
      if (!heading || !scopeRef.current) return;

      const mm = gsap.matchMedia();

      mm.add(
        {
          noMotion: "(prefers-reduced-motion: no-preference)",
          reduceMotion: MOTION_MEDIA.reduceMotion,
        },
        (context) => {
          const reduceMotion = context.conditions?.reduceMotion ?? false;
          if (!headingRef.current) return;

          if (reduceMotion) {
            gsap.set(headingRef.current, { clearProps: "transform", autoAlpha: 1 });
            return;
          }

          gsap.fromTo(
            headingRef.current,
            { autoAlpha: 0, y: 20 },
            {
              autoAlpha: 1,
              y: 0,
              duration: DURATION.editorial,
              ease: EASE.out,
              clearProps: "transform",
              scrollTrigger: {
                trigger: headingRef.current,
                start: "top 92%",
                once: true,
              },
            },
          );
        },
      );
    },
    { scope: scopeRef },
  );
}

/**
 * Scroll-scrubbed thesis reading luminance (adapted from Utsubo's character reading sweep).
 * Scrubs clause spans from muted annotation ink to primary slate ink across the reading band.
 */
export function useLuminanceClauses(
  scopeRef: RefObject<HTMLElement | null>,
  selector = "[data-luminance-clause]"
): void {
  useGSAP(
    () => {
      const container = scopeRef.current;
      if (!container) return;

      const clauses = container.querySelectorAll<HTMLElement>(selector);
      if (clauses.length === 0) return;

      const mm = gsap.matchMedia();

      mm.add(
        {
          noMotion: "(prefers-reduced-motion: no-preference)",
          reduceMotion: MOTION_MEDIA.reduceMotion,
        },
        (context) => {
          const reduceMotion = context.conditions?.reduceMotion ?? false;

          if (reduceMotion) {
            gsap.set(clauses, { color: "var(--ink-secondary)", opacity: 1 });
            return;
          }

          gsap.fromTo(
            clauses,
            { color: "#7C8796", opacity: 0.72 },
            {
              color: "#0E141B",
              opacity: 1,
              stagger: 0.14,
              ease: "none",
              scrollTrigger: {
                trigger: container,
                start: "top 76%",
                end: "center 48%",
                scrub: 0.4,
              },
            }
          );
        }
      );
    },
    { scope: scopeRef }
  );
}
