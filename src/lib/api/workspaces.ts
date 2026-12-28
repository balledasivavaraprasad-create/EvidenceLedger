import { apiRequest, ApiClientError, buildApiUrl } from "./client";
import type {
  CreateProjectRequest,
  PicoBreakdown,
  ResearchProjectDocument,
  ResearchRunDocument,
  ResearchRunStageEvent,
  ResearchRunSummary,
  StartResearchRunRequest,
  UpdateProjectRequest,
} from "./contracts";

export interface StreamRunHandlers {
  onOpen?: () => void;
  onStage: (stage: ResearchRunStageEvent) => void;
  onDone?: (payload: { run_id: string; status: ResearchRunDocument["status"] }) => void;
  onError?: (err: Error) => void;
}

/** Keep navigation working while frontend/backend deployments roll out independently. */
async function workspaceRead<T>(path: string, legacyPath: string, signal?: AbortSignal): Promise<T> {
  try { return await apiRequest<T>(path, { signal }); }
  catch (error) {
    if (!(error instanceof ApiClientError) || error.status !== 404 || signal?.aborted) throw error;
    return apiRequest<T>(legacyPath, { signal });
  }
}

export const workspacesApi = {
  parsePico(question: string): Promise<PicoBreakdown> {
    return apiRequest<PicoBreakdown>("/api/v1/research/pico/parse", {
      method: "POST",
      body: { question },
    });
  },

  listProjects(signal?: AbortSignal): Promise<ResearchProjectDocument[]> {
    return apiRequest<ResearchProjectDocument[]>("/api/v1/projects", { signal });
  },

  createProject(payload: CreateProjectRequest): Promise<ResearchProjectDocument> {
    return apiRequest<ResearchProjectDocument>("/api/v1/projects", {
      method: "POST",
      body: payload,
    });
  },

  getProject(projectId: string, signal?: AbortSignal): Promise<ResearchProjectDocument> {
    return apiRequest<ResearchProjectDocument>(`/api/v1/projects/${encodeURIComponent(projectId)}`, {
      signal,
    });
  },

  updateProject(
    projectId: string,
    payload: UpdateProjectRequest,
  ): Promise<ResearchProjectDocument> {
    return apiRequest<ResearchProjectDocument>(`/api/v1/projects/${encodeURIComponent(projectId)}`, {
      method: "PATCH",
      body: payload,
    });
  },

  listRuns(signal?: AbortSignal): Promise<ResearchRunSummary[]> {
    return workspaceRead<ResearchRunSummary[]>("/api/v1/research/run-summaries", "/api/v1/research/runs", signal);
  },

  createRun(payload: StartResearchRunRequest): Promise<ResearchRunDocument> {
    return apiRequest<ResearchRunDocument>("/api/v1/research/runs", {
      method: "POST",
      body: payload,
    });
  },

  getRun(runId: string, signal?: AbortSignal): Promise<ResearchRunDocument> {
    const path = `/api/v1/research/runs/${encodeURIComponent(runId)}`;
    return workspaceRead<ResearchRunDocument>(`${path}/view`, path, signal);
  },

  cancelRun(runId: string): Promise<ResearchRunDocument> {
    return apiRequest<ResearchRunDocument>(
      `/api/v1/research/runs/${encodeURIComponent(runId)}/cancel`,
      { method: "POST" },
    );
  },

  subscribeRunStream(runId: string, handlers: StreamRunHandlers, lastEventId?: number): () => void {
    const controller = new AbortController();
    const seenSeq = new Set<number>();

    const headers = new Headers();
    headers.set("Accept", "text/event-stream");
    if (lastEventId !== undefined && lastEventId > 0) {
      headers.set("Last-Event-ID", String(lastEventId));
    }

    void (async () => {
      try {
        const response = await fetch(
          buildApiUrl(`/api/v1/research/runs/${encodeURIComponent(runId)}/stream`),
          {
            method: "GET",
            credentials: "include",
            headers,
            signal: controller.signal,
          },
        );
        if (!response.ok || !response.body) {
          throw new Error(`Stream connection failed (${response.status})`);
        }

        handlers.onOpen?.();
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let receivedDone = false;

        while (true) {
          const { done, value } = await reader.read();
          if (done) {
            if (!controller.signal.aborted && !receivedDone) handlers.onError?.(new Error("Progress stream ended"));
            break;
          }
          buffer += decoder.decode(value, { stream: true });

          let boundary = buffer.indexOf("\n\n");
          while (boundary !== -1) {
            const rawBlock = buffer.slice(0, boundary);
            buffer = buffer.slice(boundary + 2);
            boundary = buffer.indexOf("\n\n");

            let eventType = "message";
            const dataLines: string[] = [];
            for (const line of rawBlock.split("\n")) {
              if (line.startsWith("event:")) {
                eventType = line.slice(6).trim();
              } else if (line.startsWith("data:")) {
                dataLines.push(line.slice(5).trim());
              }
            }
            if (dataLines.length === 0) continue;
            const rawJson = dataLines.join("\n");
            if (eventType === "stage") {
              const stage = JSON.parse(rawJson) as ResearchRunStageEvent;
              if (!seenSeq.has(stage.seq)) {
                seenSeq.add(stage.seq);
                handlers.onStage(stage);
              }
            } else if (eventType === "done") {
              const donePayload = JSON.parse(rawJson) as {
                run_id: string;
                status: ResearchRunDocument["status"];
              };
              receivedDone = true;
              handlers.onDone?.(donePayload);
            }
          }
        }
      } catch (err) {
        if (controller.signal.aborted) return;
        handlers.onError?.(err instanceof Error ? err : new Error("SSE stream interrupted"));
      }
    })();

    return () => controller.abort();
  },
};
