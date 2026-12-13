import type { RefObject } from "react";
import { gsap, useGSAP } from "@/motion/register";
import { DURATION, EASE } from "@/motion/tokens";

export function prefersReducedMotion(): boolean {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") {
    return true;
  }
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/**
 * Context-safe GSAP entrance choreography for routes and workspace views.
 * Targets `[data-motion="rise"]` and `[data-motion="stagger-item"]` inside containerRef.
 */
export function usePageEntrance(
  containerRef: RefObject<HTMLElement | null>,
  key: string | number = "static",
): void {
  useGSAP(
    () => {
      const container = containerRef.current;
      if (!container || prefersReducedMotion()) return;

      const heroItems = container.querySelectorAll<HTMLElement>('[data-motion="rise"]');
      const staggerItems = container.querySelectorAll<HTMLElement>('[data-motion="stagger-item"]');

      const tl = gsap.timeline({ defaults: { ease: EASE.out, clearProps: "transform,opacity" } });

      if (heroItems.length > 0) {
        tl.fromTo(
          heroItems,
          { opacity: 0, y: 14 },
          { opacity: 1, y: 0, duration: DURATION.editorial * 0.72, stagger: 0.06 },
        );
      }

      if (staggerItems.length > 0) {
        tl.fromTo(
          staggerItems,
          { opacity: 0, y: 12 },
          { opacity: 1, y: 0, duration: DURATION.ui * 1.15, stagger: 0.045 },
          heroItems.length > 0 ? "-=0.22" : 0,
        );
      }
    },
    { scope: containerRef, dependencies: [key] },
  );
}

/**
 * Animates a precision cobalt filament SVG stroke on mount / trigger change.
 */
export function useFilamentTrace(
  svgRef: RefObject<SVGSVGElement | null>,
  trigger: string | number | boolean = "init",
): void {
  useGSAP(
    () => {
      const svg = svgRef.current;
      if (!svg || prefersReducedMotion()) return;
      const paths = svg.querySelectorAll<SVGGeometryElement>('[data-filament-path="true"]');
      if (paths.length === 0) return;

      gsap.fromTo(
        paths,
        { drawSVG: "0%" },
        {
          drawSVG: "100%",
          duration: DURATION.draw,
          ease: EASE.inOut,
          stagger: 0.09,
        },
      );
    },
    { scope: svgRef, dependencies: [trigger] },
  );
}
