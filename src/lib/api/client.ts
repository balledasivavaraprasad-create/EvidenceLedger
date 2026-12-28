const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, "") ?? "";

const MUTATING_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export class ApiClientError extends Error {
  readonly status: number;
  readonly detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiClientError";
    this.status = status;
    this.detail = detail;
  }
}

export function getCookieValue(name: string): string | null {
  if (typeof document === "undefined") return null;
  const prefix = `${name}=`;
  const parts = document.cookie.split(";");
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return null;
}

export function buildApiUrl(path: string): string {
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${API_BASE}${normalized}`;
}

let inFlightRefresh: Promise<boolean> | null = null;
let inFlightCsrf: Promise<string | null> | null = null;
let inMemoryCsrfToken: string | null = null;
let onSessionExpiredCallback: (() => void) | null = null;

export function registerSessionExpiredHandler(handler: (() => void) | null): void {
  onSessionExpiredCallback = handler;
}

function captureCsrfFromResponse(response: Response): void {
  const headerToken = response.headers.get("X-CSRF-Token");
  if (headerToken) {
    inMemoryCsrfToken = headerToken;
  }
}

export async function resolveCsrfToken(): Promise<string | null> {
  const cookieVal = getCookieValue("el_csrf");
  if (cookieVal) {
    inMemoryCsrfToken = cookieVal;
    return cookieVal;
  }
  if (inMemoryCsrfToken) return inMemoryCsrfToken;
  if (!API_BASE) return null;
  if (inFlightCsrf) return inFlightCsrf;

  const controller = new AbortController();
  const deadline = globalThis.setTimeout(() => controller.abort(), 45_000);
  inFlightCsrf = (async () => {
    try {
      const resp = await fetch(buildApiUrl("/api/v1/auth/csrf"), {
        signal: controller.signal,
        method: "GET",
        credentials: "include",
      });
      captureCsrfFromResponse(resp);
      if (resp.ok) {
        const data = (await resp.json()) as { csrf_token?: string };
        if (data.csrf_token) {
          inMemoryCsrfToken = data.csrf_token;
        }
      }
      return inMemoryCsrfToken;
    } catch {
      return null;
    } finally {
      globalThis.clearTimeout(deadline);
      inFlightCsrf = null;
    }
  })();

  return inFlightCsrf;
}

async function performSingleFlightRefresh(): Promise<boolean> {
  if (inFlightRefresh) return inFlightRefresh;

  inFlightRefresh = (async () => {
    try {
      const headers = new Headers();
      const csrf = await resolveCsrfToken();
      if (csrf) {
        headers.set("X-CSRF-Token", csrf);
      }
      const response = await fetch(buildApiUrl("/api/v1/auth/refresh"), {
        method: "POST",
        credentials: "include",
        headers,
      });
      captureCsrfFromResponse(response);
      return response.ok;
    } catch {
      return false;
    } finally {
      inFlightRefresh = null;
    }
  })();

  return inFlightRefresh;
}

async function extractErrorDetail(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: unknown; message?: unknown };
    if (typeof data.detail === "string" && data.detail.trim()) {
      return data.detail;
    }
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      const first = data.detail[0] as { msg?: string };
      if (first?.msg) return first.msg;
    }
    if (typeof data.message === "string" && data.message.trim()) {
      return data.message;
    }
  } catch {
    // Non-JSON error body
  }
  if (response.status === 429) {
    return "Too many requests. Please wait a moment and try again.";
  }
  if (response.status >= 500) {
    return "Server temporarily unavailable. Please try again shortly.";
  }
  return `Request failed with status ${response.status}`;
}

export interface ApiRequestOptions {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  signal?: AbortSignal;
  timeoutMs?: number;
  skipAuthRefresh?: boolean;
}

export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const { method = "GET", body, signal, timeoutMs = 20000, skipAuthRefresh = false } = options;

  const controller = new AbortController();
  const timeoutHandle = globalThis.setTimeout(() => controller.abort(), timeoutMs);
  const onExternalAbort = () => controller.abort();
  signal?.addEventListener("abort", onExternalAbort, { once: true });

  const execute = async () => {
    const headers = new Headers();
    if (body !== undefined) {
      headers.set("Content-Type", "application/json");
    }
    if (MUTATING_METHODS.has(method)) {
      const csrf = await resolveCsrfToken();
      if (csrf) {
        headers.set("X-CSRF-Token", csrf);
      }
    }
    const resp = await fetch(buildApiUrl(path), {
      method,
      credentials: "include",
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
    captureCsrfFromResponse(resp);
    return resp;
  };

  try {
    let response = await execute();

    if (
      response.status === 401 &&
      !skipAuthRefresh &&
      !controller.signal.aborted &&
      response.headers.get("X-Session-Refresh") !== "unavailable" &&
      !path.startsWith("/api/v1/auth/login") &&
      !path.startsWith("/api/v1/auth/refresh") &&
      !path.startsWith("/api/v1/auth/mfa/challenge")
    ) {
      const refreshed = await performSingleFlightRefresh();
      if (refreshed) {
        response = await execute();
      } else {
        if (!controller.signal.aborted) onSessionExpiredCallback?.();
      }
    }

    if (!response.ok) {
      const detail = await extractErrorDetail(response);
      throw new ApiClientError(response.status, detail);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof ApiClientError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiClientError(408, "Request timed out or was cancelled");
    }
    throw new ApiClientError(0, "Network error reaching EvidenceLedger API");
  } finally {
    globalThis.clearTimeout(timeoutHandle);
    signal?.removeEventListener("abort", onExternalAbort);
  }
}
