import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { DURATION, EASE } from "@/motion/tokens";

let registered = false;

/** Register the motion tools used by the interface once at startup. */
export function registerMotion(): void {
  if (registered || typeof window === "undefined") return;

  gsap.registerPlugin(useGSAP, ScrollTrigger);
  ScrollTrigger.config({ ignoreMobileResize: true });
  gsap.defaults({ duration: DURATION.editorial, ease: EASE.out });
  registered = true;
}

export { gsap, useGSAP, ScrollTrigger };
