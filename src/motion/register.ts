import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { ScrollToPlugin } from "gsap/ScrollToPlugin";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { DURATION, EASE } from "@/motion/tokens";

let registered = false;

/**
 * Registers the exact GSAP plugins used across The Living Folio once at startup
 * and configures global easing/duration defaults.
 */
export function registerMotion(): void {
  if (registered || typeof window === "undefined") {
    return;
  }

  gsap.registerPlugin(
    useGSAP,
    ScrollTrigger,
    ScrollToPlugin
  );

  ScrollTrigger.config({ ignoreMobileResize: true });

  gsap.defaults({
    duration: DURATION.editorial,
    ease: EASE.out,
  });

  registered = true;
}

export {
  gsap,
  useGSAP,
  ScrollTrigger,
  ScrollToPlugin,
};
