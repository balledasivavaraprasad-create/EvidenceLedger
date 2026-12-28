import type { ResearchProjectDocument } from "@/lib/api/contracts";
import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/lib/auth/AuthContext";
import { workspacesApi } from "@/lib/api/workspaces";
import { literatureApi } from "@/lib/api/literature";
import { routeLoaderFor } from "./routes";

/** Speculate only on user intent, never the whole sidebar or research execution. */
export function useNavigationIntent() {
  const { status } = useAuth();
  const client = useQueryClient();
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    const inFlightDestinations = new Set<string>();
    const connection = (navigator as Navigator & { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
    const constrained = connection?.saveData || /(^|-)2g$/.test(connection?.effectiveType ?? "");
    const prefetch = (anchor: HTMLAnchorElement) => {
      if (constrained || anchor.hasAttribute("download") || (anchor.target && anchor.target !== "_self")) return;
      const url = new URL(anchor.href, location.href);
      if (url.origin !== location.origin || url.pathname === location.pathname) return;
      const load = routeLoaderFor(url.pathname);
      if (!load || (url.pathname.startsWith("/app") && status !== "authenticated")) return;
      void load.load().catch(() => undefined);
      if (status !== "authenticated" || inFlightDestinations.has(url.pathname) || inFlightDestinations.size >= 2) return;
      const tasks: Promise<unknown>[] = [];
      // Reuse the destination's exact query key, staleness and single-flight cache.
      const options = { staleTime: 30_000, retry: false as const };
      const path = url.pathname;
      if (path === "/app" || path === "/app/projects") {
        tasks.push(client.prefetchQuery({ ...options, queryKey: ["projects"], queryFn: ({ signal }) => workspacesApi.listProjects(signal) }));
      }
      if (path === "/app" || path === "/app/history" || /^\/app\/projects\/[^/]+$/.test(path)) {
        tasks.push(client.prefetchQuery({ ...options, queryKey: ["research-runs"], queryFn: ({ signal }) => workspacesApi.listRuns(signal) }));
      }
      if (path === "/app/history") {
        tasks.push(client.prefetchQuery({ ...options, queryKey: ["literature-history"], queryFn: ({ signal }) => literatureApi.listHistory(30, signal) }));
      }
      const projectId = path.match(/^\/app\/projects\/([^/]+)$/)?.[1];
      if (projectId) {
        const cached = client.getQueryData<ResearchProjectDocument[]>(["projects"])?.find(project => project._id === projectId);
        const listUpdatedAt = client.getQueryState(["projects"])?.dataUpdatedAt ?? 0;
        const detailUpdatedAt = client.getQueryState(["project", projectId])?.dataUpdatedAt ?? 0;
        if (cached && listUpdatedAt > detailUpdatedAt) client.setQueryData(["project", projectId], cached, { updatedAt: listUpdatedAt });
        tasks.push(client.prefetchQuery({ ...options, queryKey: ["project", projectId], queryFn: ({ signal }) => workspacesApi.getProject(projectId, signal) }));
      }
      const runId = path.match(/^\/app\/research\/([^/]+)$/)?.[1];
      if (runId) {
        tasks.push(client.prefetchQuery({ ...options, queryKey: ["research-run", runId], queryFn: ({ signal }) => workspacesApi.getRun(runId, signal) }));
      }
      if (tasks.length) {
        inFlightDestinations.add(path);
        void Promise.all(tasks).finally(() => inFlightDestinations.delete(path));
      }
    };
    const anchorFor = (event: Event) => event.target instanceof Element ? event.target.closest<HTMLAnchorElement>("a[href]") : null;
    const cancel = () => clearTimeout(timer);
    const immediate = (event: Event) => { cancel(); const anchor = anchorFor(event); if (anchor) prefetch(anchor); };
    const hover = (event: PointerEvent) => {
      if (event.pointerType !== "mouse") return;
      const anchor = anchorFor(event);
      if (!anchor || (event.relatedTarget instanceof Node && anchor.contains(event.relatedTarget))) return;
      cancel();
      timer = setTimeout(() => prefetch(anchor), 80);
    };
    document.addEventListener("pointerover", hover, { passive: true });
    document.addEventListener("pointerout", cancel, { passive: true });
    document.addEventListener("focusin", immediate);
    document.addEventListener("pointerdown", immediate, { passive: true });
    return () => {
      cancel();
      document.removeEventListener("pointerover", hover);
      document.removeEventListener("pointerout", cancel);
      document.removeEventListener("focusin", immediate);
      document.removeEventListener("pointerdown", immediate);
    };
  }, [client, status]);
}
