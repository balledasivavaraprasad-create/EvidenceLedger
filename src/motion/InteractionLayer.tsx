import { useLocation } from "react-router-dom";
import { useRef, type ReactNode, type CSSProperties } from "react";
import { gsap, useGSAP } from "@/motion/register";
import { DURATION, EASE } from "@/motion/tokens";

const motionStyle = {
  "--motion-press": DURATION.instant * 1000 + "ms",
  "--motion-hover": DURATION.micro * 1000 + "ms",
  "--motion-control": DURATION.ui * 1000 + "ms",
  "--motion-panel": DURATION.panel * 1000 + "ms",
  "--motion-ease": EASE.folioCss,
  "--motion-spring": EASE.springCss,
} as CSSProperties;

/** Delegated enhancement survives route changes without observing reading content. */
export function InteractionLayer({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const root = useRef<HTMLDivElement>(null);
  useGSAP((_context, contextSafe) => {
    const host = root.current;
    if (!host || !contextSafe) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    const fine = window.matchMedia("(hover: hover) and (pointer: fine)");
    const moving = new Set<HTMLElement>();
    const details = new Map<HTMLDetailsElement, boolean>();
    const magnets = new WeakMap<HTMLElement, { x: ReturnType<typeof gsap.quickTo>; y: ReturnType<typeof gsap.quickTo> }>();
    let frame = 0;
    let lastPointer: PointerEvent | null = null;

    const reset = (element: HTMLElement) => {
      const magnet = magnets.get(element);
      magnet?.x(0);
      magnet?.y(0);
      element.style.removeProperty("--material-active");
    };
    const track = contextSafe(() => {
      frame = 0;
      const event = lastPointer;
      if (!event || reduced.matches || !fine.matches || event.buttons) return;
      const target = event.target instanceof Element ? event.target : null;
      const material = target?.closest<HTMLElement>("[data-material]");
      if (material) {
        const box = material.getBoundingClientRect();
        material.style.setProperty("--material-x", (event.clientX - box.left) + "px");
        material.style.setProperty("--material-y", (event.clientY - box.top) + "px");
        material.style.setProperty("--material-active", "1");
        moving.add(material);
      }
      const cta = target?.closest<HTMLElement>("[data-magnetic]");
      if (!cta || cta.matches(":disabled, [aria-disabled=true]")) return;
      let magnet = magnets.get(cta);
      if (!magnet) {
        magnet = {
          x: gsap.quickTo(cta, "x", { duration: DURATION.panel, ease: EASE.out }),
          y: gsap.quickTo(cta, "y", { duration: DURATION.panel, ease: EASE.out }),
        };
        magnets.set(cta, magnet);
      }
      const box = cta.getBoundingClientRect();
      magnet.x(Math.max(-4, Math.min(4, (event.clientX - box.left - box.width / 2) * 0.045)));
      magnet.y(Math.max(-3, Math.min(3, (event.clientY - box.top - box.height / 2) * 0.07)));
      moving.add(cta);
    }) as () => void;

    const onMove = (event: PointerEvent) => {
      lastPointer = event;
      if (!frame) frame = requestAnimationFrame(track);
    };
    const onOut = (event: PointerEvent) => {
      moving.forEach(element => {
        if (!(event.relatedTarget instanceof Node) || !element.contains(event.relatedTarget)) { reset(element); moving.delete(element); }
      });
    };
    const onSummary = contextSafe((event: MouseEvent) => {
      const summary = event.target instanceof Element ? event.target.closest("summary") : null;
      const panel = summary?.parentElement;
      if (!(panel instanceof HTMLDetailsElement) || !summary || reduced.matches || event.defaultPrevented) return;
      event.preventDefault();
      const open = details.has(panel) ? !details.get(panel) : !panel.open;
      details.set(panel, open);
      panel.dataset.disclosureState = open ? "open" : "closed";
      const current = panel.getBoundingClientRect().height;
      gsap.killTweensOf(panel);
      panel.open = true;
      panel.style.height = "auto";
      const full = panel.getBoundingClientRect().height;
      const style = getComputedStyle(panel);
      const closed = (summary as HTMLElement).offsetHeight
        + parseFloat(style.paddingTop) + parseFloat(style.paddingBottom)
        + parseFloat(style.borderTopWidth) + parseFloat(style.borderBottomWidth)
        + parseFloat(getComputedStyle(summary).marginTop) + parseFloat(getComputedStyle(summary).marginBottom);
      if (!open && panel.contains(document.activeElement) && document.activeElement !== summary) (summary as HTMLElement).focus();
      panel.style.overflow = "clip";
      gsap.fromTo(panel, { height: current }, {
        height: open ? full : closed, duration: DURATION.panel, ease: EASE.out,
        overwrite: true,
        onComplete: () => {
          panel.open = open;
          panel.style.removeProperty("height");
          panel.style.removeProperty("overflow");
          details.delete(panel);
          delete panel.dataset.disclosureState;
        },
      });
    }) as (event: MouseEvent) => void;
    const onPreference = () => {
      moving.forEach(element => {
        gsap.killTweensOf(element);
        gsap.set(element, { x: 0, y: 0 });
        element.style.removeProperty("--material-active");
      });
      details.forEach((open, panel) => {
        gsap.killTweensOf(panel);
        panel.open = open;
        panel.style.removeProperty("height");
        panel.style.removeProperty("overflow");
        delete panel.dataset.disclosureState;
      });
      details.clear();
    };
    host.addEventListener("pointermove", onMove, { passive: true });
    host.addEventListener("pointerout", onOut);
    host.addEventListener("click", onSummary);
    reduced.addEventListener("change", onPreference);
    fine.addEventListener("change", onPreference);
    return () => {
      cancelAnimationFrame(frame);
      host.removeEventListener("pointermove", onMove);
      host.removeEventListener("pointerout", onOut);
      host.removeEventListener("click", onSummary);
      reduced.removeEventListener("change", onPreference);
      fine.removeEventListener("change", onPreference);
      onPreference();
    };
  }, { scope: root, dependencies: [pathname], revertOnUpdate: true });
  return <div ref={root} className="interaction-layer" style={motionStyle}>{children}</div>;
}
