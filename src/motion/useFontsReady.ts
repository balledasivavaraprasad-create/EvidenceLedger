import { useEffect, useState } from "react";
import { ScrollTrigger } from "@/motion/register";

/**
 * Resolves once web fonts finish loading (or after a short fallback timeout)
 * and notifies ScrollTrigger to recalculate layout offsets if fonts arrive late.
 */
export function useFontsReady(timeoutMs = 500): boolean {
  const [ready, setReady] = useState(() => {
    if (typeof document === "undefined" || !("fonts" in document)) {
      return true;
    }
    return document.fonts.status === "loaded";
  });

  useEffect(() => {
    if (ready) {
      return;
    }

    let active = true;

    if (typeof document === "undefined" || !("fonts" in document)) {
      setReady(true);
      return;
    }

    const timer = window.setTimeout(() => {
      if (active) {
        setReady(true);
      }
    }, timeoutMs);

    document.fonts.ready
      .then(() => {
        if (!active) return;
        window.clearTimeout(timer);
        setReady(true);
        ScrollTrigger.refresh();
      })
      .catch(() => {
        if (active) {
          window.clearTimeout(timer);
          setReady(true);
        }
      });

    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [ready, timeoutMs]);

  return ready;
}
