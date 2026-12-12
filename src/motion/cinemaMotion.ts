import { gsap } from "@/motion/register";

/**
 * Attaches smooth pointer-responsive translation to an overlay container
 * on fine-pointer desktop devices when reduced motion is off.
 */
export function attachPointerDamping(
  triggerEl: HTMLElement,
  targetEl: HTMLElement,
  maxShiftX = 6,
  maxShiftY = 4,
): () => void {
  const finePointer = window.matchMedia("(pointer: fine)").matches;
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!finePointer || reduceMotion) {
    return () => {};
  }

  const xTo = gsap.quickTo(targetEl, "x", { duration: 0.48, ease: "power3.out" });
  const yTo = gsap.quickTo(targetEl, "y", { duration: 0.48, ease: "power3.out" });

  const onMove = (e: PointerEvent) => {
    const rect = triggerEl.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    const nx = (e.clientX - rect.left) / rect.width - 0.5;
    const ny = (e.clientY - rect.top) / rect.height - 0.5;
    xTo(nx * maxShiftX * 2);
    yTo(ny * maxShiftY * 2);
  };

  const onLeave = () => {
    xTo(0);
    yTo(0);
  };

  triggerEl.addEventListener("pointermove", onMove, { passive: true });
  triggerEl.addEventListener("pointerleave", onLeave);

  return () => {
    triggerEl.removeEventListener("pointermove", onMove);
    triggerEl.removeEventListener("pointerleave", onLeave);
    gsap.set(targetEl, { x: 0, y: 0 });
  };
}

/**
 * Distinct scene-tailored entrance choreography so adjacent chapters never repeat
 * a uniform fade preset.
 */
export function animateSceneTransition(container: HTMLElement, sceneIndex: number): void {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    gsap.set(container, { autoAlpha: 1, clearProps: "transform,clipPath" });
    return;
  }

  switch (sceneIndex) {
    case 0:
      // Scene 01: Vertical aperture wipe echoing paper fiber edge
      gsap.fromTo(
        container,
        { autoAlpha: 0, clipPath: "inset(0% 0% 18% 0%)" },
        {
          autoAlpha: 1,
          clipPath: "inset(0% 0% 0% 0%)",
          duration: 0.62,
          ease: "power3.out",
          clearProps: "clipPath",
        },
      );
      break;
    case 1:
      // Scene 02: Architectural lateral hinge reveal
      gsap.fromTo(
        container,
        { autoAlpha: 0, x: -24, scale: 0.985 },
        {
          autoAlpha: 1,
          x: 0,
          scale: 1,
          duration: 0.65,
          ease: "power3.out",
          clearProps: "transform",
        },
      );
      break;
    case 2:
      // Scene 03: Depth lens convergence into chiaroscuro Conditions Gallery
      gsap.fromTo(
        container,
        { autoAlpha: 0, scale: 1.035, y: 12 },
        {
          autoAlpha: 1,
          scale: 1,
          y: 0,
          duration: 0.68,
          ease: "power2.out",
          clearProps: "transform",
        },
      );
      break;
    case 3:
      // Scene 04: Contrasting upward rise mirroring overhead tension
      gsap.fromTo(
        container,
        { autoAlpha: 0, y: 26 },
        {
          autoAlpha: 1,
          y: 0,
          duration: 0.6,
          ease: "power3.out",
          clearProps: "transform",
        },
      );
      break;
    default:
      // Scene 05: Precision vertical nadir lock into quiet resolution
      gsap.fromTo(
        container,
        { autoAlpha: 0, y: -22 },
        {
          autoAlpha: 1,
          y: 0,
          duration: 0.64,
          ease: "power2.out",
          clearProps: "transform",
        },
      );
      break;
  }
}
