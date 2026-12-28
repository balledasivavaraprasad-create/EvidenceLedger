import { useLayoutEffect, useRef, type ReactNode } from "react";
import { useLocation } from "react-router-dom";
import { gsap } from "@/motion/register";

/** One measured selection surface, rather than separate backgrounds jumping between rows. */
export function NavigationGroup({ label, children }: { label: string; children: ReactNode }) {
  const root = useRef<HTMLElement>(null);
  const marker = useRef<HTMLSpanElement>(null);
  const { pathname } = useLocation();
  const positioned = useRef(false);
  useLayoutEffect(() => {
    const nav = root.current;
    const surface = marker.current;
    if (!nav || !surface) return;
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const measure = () => {
      const selected = nav.querySelector<HTMLElement>('a[aria-current="page"]');
      const box = nav.getBoundingClientRect();
      if (!selected || !box.width) { gsap.set(surface, { opacity: 0 }); return; }
      const row = selected.getBoundingClientRect();
      const values = { x: row.left - box.left, y: row.top - box.top, width: row.width, height: row.height, opacity: 1 };
      if (!positioned.current || media.matches) { gsap.killTweensOf(surface); gsap.set(surface, values); }
      else gsap.to(surface, { ...values, duration: .34, ease: "folioEditorial", overwrite: true });
      positioned.current = true;
    };
    measure();
    const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(measure);
    observer?.observe(nav);
    nav.querySelectorAll("a").forEach((row) => observer?.observe(row));
    media.addEventListener("change", measure);
    return () => { observer?.disconnect(); media.removeEventListener("change", measure); gsap.killTweensOf(surface); };
  }, [pathname]);
  return <nav ref={root} aria-label={label} className="workspace-nav-group"><span ref={marker} aria-hidden="true" className="workspace-nav-marker" />{children}</nav>;
}
