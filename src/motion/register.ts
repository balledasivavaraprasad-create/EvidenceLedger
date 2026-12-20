import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { CustomEase } from "gsap/CustomEase";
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
    CustomEase,
    useGSAP,
    ScrollTrigger,
    ScrollToPlugin
  );

  CustomEase.create("folioEditorial", "0.22,1,0.36,1");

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
