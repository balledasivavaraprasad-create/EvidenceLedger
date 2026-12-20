export const DURATION = {
  instant: 0.1,
  micro: 0.18,
  ui: 0.26,
  panel: 0.34,
  editorial: 0.68,
  draw: 0.78,
} as const;

export const EASE = {
  out: "power3.out",
  spring: "back.out(1.15)",
  inOut: "power2.inOut",
  springCss: "cubic-bezier(.2,.9,.25,1.12)",
  folioCss: "cubic-bezier(0.16, 1, 0.3, 1)",
  scrub: "none",
} as const;

export const MOTION_MEDIA = {
  isDesktop: "(min-width: 1024px) and (prefers-reduced-motion: no-preference)",
  isMobile: "(max-width: 1023px) and (prefers-reduced-motion: no-preference)",
  reduceMotion: "(prefers-reduced-motion: reduce)",
} as const;
