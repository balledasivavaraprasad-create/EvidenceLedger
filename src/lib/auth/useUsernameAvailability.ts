import { useEffect, useState } from "react";
import { authApi } from "@/lib/api/auth";
import { normalizeUsernameInput, USERNAME_REGEX } from "@/lib/validation/authSchemas";

export type UsernameCheckState =
  | { status: "idle"; message: string | null; normalized: string }
  | { status: "checking"; message: string; normalized: string }
  | { status: "available"; message: string; normalized: string }
  | { status: "unavailable"; message: string; normalized: string }
  | { status: "invalid"; message: string; normalized: string };

export function useUsernameAvailability(rawUsername: string): UsernameCheckState {
  const normalized = normalizeUsernameInput(rawUsername);
  const [state, setState] = useState<UsernameCheckState>({
    status: "idle",
    message: null,
    normalized: "",
  });

  useEffect(() => {
    if (!normalized) {
      setState({ status: "idle", message: null, normalized: "" });
      return;
    }

    if (!USERNAME_REGEX.test(normalized)) {
      setState({
        status: "invalid",
        normalized,
        message: "Use 3-30 lowercase letters, digits, dots, underscores, or hyphens.",
      });
      return;
    }

    setState({
      status: "checking",
      normalized,
      message: "Checking availability…",
    });

    const controller = new AbortController();
    const timer = globalThis.setTimeout(() => {
      void (async () => {
        try {
          const res = await authApi.checkUsername(normalized, controller.signal);
          if (controller.signal.aborted) return;
          if (res.available) {
            setState({
              status: "available",
              normalized: res.normalized,
              message: `@${res.normalized} is available`,
            });
          } else {
            setState({
              status: "unavailable",
              normalized: res.normalized,
              message: res.reason ?? "This username is already taken",
            });
          }
        } catch {
          if (!controller.signal.aborted) {
            setState({ status: "idle", message: null, normalized });
          }
        }
      })();
    }, 320);

    return () => {
      globalThis.clearTimeout(timer);
      controller.abort();
    };
  }, [normalized]);

  return state;
}
