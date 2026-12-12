export const DURATION = {
  micro: 0.18,
  ui: 0.32,
  editorial: 0.68,
  draw: 0.78,
} as const;

export const EASE = {
  out: "power3.out",
  inOut: "power2.inOut",
  scrub: "none",
} as const;

export const MOTION_MEDIA = {
  isDesktop: "(min-width: 1024px) and (prefers-reduced-motion: no-preference)",
  isMobile: "(max-width: 1023px) and (prefers-reduced-motion: no-preference)",
  reduceMotion: "(prefers-reduced-motion: reduce)",
} as const;
