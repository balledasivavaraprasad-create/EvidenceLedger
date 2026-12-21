import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import { useAuth } from "@/lib/auth/AuthContext";
import { routeLoaderFor, routeLoaders } from "./routes";

const PRIMARY_ROUTES = ["/app", "/app/projects", "/app/history", "/app/search", "/app/evidence", "/app/memory"];

/** Warm only navigation code, one idle download at a time; never start API/research work. */
export function useIdleRoutePreparation() {
  const { status } = useAuth();
  const { pathname } = useLocation();
  useEffect(() => {
    const connection = (navigator as Navigator & { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
    if (status !== "authenticated" || !pathname.startsWith("/app") || connection?.saveData || /(^|-)2g$/.test(connection?.effectiveType ?? "")) return;
    let cancelled = false;
    let idle = 0;
    let index = 0;
    let timer = 0;
    const current = routeLoaderFor(pathname);
    const queue = [...PRIMARY_ROUTES.map(routeLoaderFor), routeLoaders.ResearchSynthesisPage, routeLoaders.ProjectWorkspacePage, routeLoaders.PaperDetailPage].filter(route => route && route !== current);
    const next = () => {
      if (cancelled || document.visibilityState === "hidden" || index >= queue.length) return;
      const prepare = () => {
        if (cancelled) return;
        const route = queue[index++];
        void route?.load().catch(() => undefined).finally(next);
      };
      if (typeof window.requestIdleCallback === "function") idle = window.requestIdleCallback(prepare, { timeout: 2000 });
      else timer = window.setTimeout(prepare, 250);
    };
    // Effects run after commit; the idle scheduler gives current rendering/input priority.
    next();
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
      if (idle && typeof window.cancelIdleCallback === "function") window.cancelIdleCallback(idle);
    };
  }, [pathname, status]);
}
