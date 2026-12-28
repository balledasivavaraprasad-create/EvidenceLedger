import { useLayoutEffect, useRef, type HTMLAttributes } from "react";
import { gsap } from "@/motion/register";
import { DURATION, EASE } from "@/motion/tokens";

interface SelectionGroupProps extends HTMLAttributes<HTMLDivElement> { value: string; }

export function SelectionGroup({ value, children, className = "", ...props }: SelectionGroupProps) {
  const root = useRef<HTMLDivElement>(null);
  const indicator = useRef<HTMLSpanElement>(null);
  const positioned = useRef(false);
  useLayoutEffect(() => {
    const group = root.current;
    const track = indicator.current;
    if (!group || !track) return;
    const update = () => {
      const selected = group.querySelector<HTMLElement>('[aria-pressed="true"]');
      if (!selected) return;
      const box = selected.getBoundingClientRect();
      const parent = group.getBoundingClientRect();
      const geometry = { x: box.left - parent.left - group.clientLeft, y: box.top - parent.top - group.clientTop, width: box.width, height: box.height };
      if (!positioned.current || window.matchMedia("(prefers-reduced-motion: reduce)").matches) gsap.set(track, geometry);
      else gsap.to(track, { ...geometry, duration: DURATION.ui, ease: EASE.spring, overwrite: true });
      positioned.current = true;
    };
    update();
    if (typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(update);
    observer.observe(group);
    group.querySelectorAll("button").forEach(button => observer.observe(button));
    return () => { observer.disconnect(); gsap.killTweensOf(track); };
  }, [value]);
  return <div {...props} role="group" ref={root} data-selection-group className={className}>
    <span ref={indicator} className="selection-indicator" aria-hidden="true" />
    {children}
  </div>;
}
