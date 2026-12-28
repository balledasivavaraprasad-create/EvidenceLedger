import { type RefObject, useEffect, useRef } from "react";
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
 * Targets `[data-motion="rise"]`, `[data-motion="stagger-item"]`, and `[data-motion="bar-fill"]`.
 */
export function usePageEntrance(
  containerRef: RefObject<HTMLElement | null>,
  key: string | number = "static",
): void {
  useGSAP(
    () => {
      const container = containerRef.current;
      if (!container || prefersReducedMotion()) return;

      const routeRule = container.querySelector<HTMLElement>('[data-motion="route-rule"]');
      const heroItems = Array.from(container.querySelectorAll<HTMLElement>('[data-motion="rise"], .studio-composer')).filter((item) => !item.querySelector("h1"));
      if (heroItems.length === 0) heroItems.push(...Array.from(container.querySelectorAll<HTMLElement>(".studio-route > div > section")).slice(0, 3));
      const headline = container.querySelector("h1");
      if (headline) gsap.fromTo(headline, { opacity: 0.8, y: 8 }, { opacity: 1, y: 0, duration: DURATION.ui, ease: "folioEditorial", clearProps: "transform,opacity" });
      const staggerItems = Array.from(container.querySelectorAll<HTMLElement>('[data-motion="stagger-item"]')).slice(0, 8);
      const bars = container.querySelectorAll<HTMLElement>('[data-motion="bar-fill"]');

      const tl = gsap.timeline({
        defaults: { ease: "folioEditorial", clearProps: "transform,opacity" },
      });

      if (routeRule) {
        tl.fromTo(
          routeRule,
          { scaleX: 0, opacity: 0.9, transformOrigin: "left center" },
          { scaleX: 1, opacity: 0, duration: 0.65, ease: "power3.out" },
          0,
        );
      }

      if (heroItems.length > 0) {
        tl.fromTo(
          heroItems,
          { opacity: 0.8, y: 8, scale: 0.995 },
          {
            opacity: 1,
            y: 0,
            scale: 1,
            duration: DURATION.ui,
            stagger: 0.025,
          },
          0,
        );
      }

      if (staggerItems.length > 0) {
        tl.fromTo(
          staggerItems,
          { opacity: 0.8, y: 8, scale: 0.995 },
          {
            opacity: 1,
            y: 0,
            scale: 1,
            duration: DURATION.ui,
            stagger: 0.02,
          },
          0,
        );
      }

      if (bars.length > 0) {
        tl.fromTo(
          bars,
          { scaleX: 0, transformOrigin: "left center" },
          {
            scaleX: 1,
            duration: 0.6,
            stagger: 0.05,
            ease: "power3.out",
          },
          0.22,
        );
      }
    },
    { scope: containerRef, dependencies: [key], revertOnUpdate: true },
  );
}

/**
 * Smooth GSAP numeric count-up for telemetry counters.
 * Respects `prefers-reduced-motion` by displaying the final integer immediately.
 */
export function useCountUp(
  ref: RefObject<HTMLElement | null>,
  target: number,
  duration = 0.65,
): void {
  const prevValueRef = useRef(0);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    if (prefersReducedMotion()) {
      prevValueRef.current = target;
      el.textContent = String(target);
      return;
    }

    const proxy = { val: prevValueRef.current };
    const tween = gsap.to(proxy, {
      val: target,
      duration,
      ease: "power3.out",
      onUpdate: () => {
        if (ref.current) {
          ref.current.textContent = String(Math.round(proxy.val));
        }
      },
      onComplete: () => {
        prevValueRef.current = target;
        if (ref.current) {
          ref.current.textContent = String(target);
        }
      },
    });

    return () => {
      tween.kill();
    };
  }, [ref, target, duration]);
}

/**
 * Pointer-tracked elevation + specular highlight for `[data-hover-card="true"]` elements.
 * Uses only transform elevation and radial CSS variables on hover-capable fine pointers.
 */
export function useInteractiveCards(
  containerRef: RefObject<HTMLElement | null>,
  key: string | number = "static",
): void {
  useGSAP(
    () => {
      const container = containerRef.current;
      if (!container) return;
      const media = gsap.matchMedia();
      media.add("(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)", () => {
        // Delegate to include history rows that arrive after the initial render.
        let current: HTMLElement | null = null;
        let frame = 0;
        let x = 0, y = 0;
        const paint = () => {
          frame = 0;
          if (!current) return;
          const rect = current.getBoundingClientRect();
          current.style.setProperty("--card-mx", (x - rect.left) + "px");
          current.style.setProperty("--card-my", (y - rect.top) + "px");
        };
        const leave = () => {
          cancelAnimationFrame(frame);
          frame = 0;
          current?.style.removeProperty("--card-glow-opacity");
          current = null;
        };
        const move = (event: PointerEvent) => {
          if (event.pointerType === "touch") return;
          const card = event.target instanceof Element
            ? event.target.closest<HTMLElement>('[data-hover-card="true"]') : null;
          if (card !== current) {
            leave();
            current = card;
            current?.style.setProperty("--card-glow-opacity", "1");
          }
          if (!card) return;
          x = event.clientX;
          y = event.clientY;
          if (!frame) frame = requestAnimationFrame(paint);
        };
        container.addEventListener("pointermove", move, { passive: true });
        container.addEventListener("pointerleave", leave);
        container.addEventListener("pointercancel", leave);
        return () => {
          leave();
          container.removeEventListener("pointermove", move);
          container.removeEventListener("pointerleave", leave);
          container.removeEventListener("pointercancel", leave);
        };
      });
      return () => media.revert();
    },
    { scope: containerRef, dependencies: [key], revertOnUpdate: true },
  );
}

/**
 * Animates precision cobalt filament SVG strokes and node calipers on mount / trigger change.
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
      const nodes = svg.querySelectorAll<SVGGraphicsElement>('[data-filament-node="true"]');

      paths.forEach((path, idx) => {
        if (typeof path.getTotalLength !== "function") return;
        const length = path.getTotalLength();
        if (!Number.isFinite(length) || length <= 0) return;
        gsap.set(path, { strokeDasharray: length, strokeDashoffset: length });
        gsap.to(path, {
          strokeDashoffset: 0,
          duration: DURATION.draw,
          delay: idx * 0.08,
          ease: EASE.inOut,
          clearProps: "strokeDasharray,strokeDashoffset",
        });
      });

      if (nodes.length > 0) {
        gsap.fromTo(
          nodes,
          { opacity: 0, scale: 0.72, transformOrigin: "center center" },
          {
            opacity: 1,
            scale: 1,
            duration: 0.38,
            stagger: 0.07,
            delay: 0.14,
            ease: "back.out(1.6)",
            clearProps: "transform,opacity",
          },
        );
      }
    },
    { scope: svgRef, dependencies: [trigger] },
  );
}
