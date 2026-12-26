import { useEffect, useRef, useState } from "react";
import { preconnect } from "react-dom";
import { Button } from "@/components/ui/Button";
import { routeLoaders } from "@/lib/navigation/routes";
import { authApi } from "@/lib/api/auth";
import { ApiClientError } from "@/lib/api/client";

export interface GoogleSignInButtonProps {
  onError: (message: string) => void;
  label?: string;
}

export function GoogleSignInButton({
  onError,
  label = "Continue with Google",
}: GoogleSignInButtonProps) {
  const [loading, setLoading] = useState(false);
  const pending = useRef<AbortController | null>(null);
  const preparation = useRef<AbortController | null>(null);
  const prepared = useRef<Promise<{ url: string; expires: number } | null> | null>(null);
  const [slow, setSlow] = useState(false);
  const [oauthEnabled, setOauthEnabled] = useState<boolean | null>(null);

  useEffect(() => {
    preconnect("https://accounts.google.com");
    const controller = new AbortController();
    preparation.current = controller;
    const started = Date.now();
    prepared.current = Promise.resolve().then(async () => {
      if (controller.signal.aborted) return null;
      const cap = await authApi.getCapabilities(controller.signal);
      if (controller.signal.aborted) return null;
      setOauthEnabled(cap.google_oauth_enabled);
      // Reserve most of the ten-minute state lifetime for account selection.
      return cap.authorization_url ? { url: cap.authorization_url, expires: started + 60_000 } : null;
    }).catch(() => null);
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!loading) return;
    const timer = window.setTimeout(() => setSlow(true), 4000);
    return () => window.clearTimeout(timer);
  }, [loading]);

  const cancel = () => {
    preparation.current?.abort();
    pending.current?.abort();
    pending.current = null;
    setLoading(false);
    setSlow(false);
  };

  useEffect(() => {
    const restore = (event: PageTransitionEvent) => {
      if (event.persisted) {
        prepared.current = null;
        cancel();
      }
    };
    window.addEventListener("pageshow", restore);
    return () => {
      pending.current?.abort();
      window.removeEventListener("pageshow", restore);
    };
  }, []);

  const handleClick = async () => {
    if (pending.current) return;
    const controller = new AbortController();
    pending.current = controller;
    onError("");
    setLoading(true);
    try {
      const redirect = prepared.current;
      prepared.current = null;
      // Cache only the static callback module, never a user's OAuth state.
      void routeLoaders.OAuthCallbackPage.load().catch(() => undefined);
      const ready = await redirect;
      if (controller.signal.aborted) return;
      const authorization_url = ready && Date.now() < ready.expires
        ? ready.url
        : (await authApi.startGoogleOAuth(controller.signal)).authorization_url;
      if (!controller.signal.aborted) window.location.assign(authorization_url);
    } catch (err) {
      if (controller.signal.aborted) return;
      cancel();
      if (err instanceof ApiClientError && err.status === 408) {
        onError("The sign-in service took too long to respond. Please try again.");
      } else if (err instanceof ApiClientError && err.status === 0) {
        onError("Couldn’t reach EvidenceLedger. Check your connection and try again.");
      } else {
        onError(err instanceof ApiClientError ? err.detail : "Unable to start Google sign-in right now.");
      }
    }
  };

  return (
    <div className="space-y-1.5">
      <Button
        type="button"
        variant="secondary"
        size="md"
        loading={loading}
        disabled={oauthEnabled === false}
        onClick={() => {
          void handleClick();
        }}
        className="w-full justify-center bg-[#F4F2ED]! text-[#131313]! hover:bg-white!"
        leftIcon={
          <svg className="h-4 w-4" viewBox="0 0 24 24" aria-hidden="true">
            <path
              fill="#7f7f7f"
              d="M23.745 12.27c0-.79-.07-1.54-.19-2.27H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-8.97Z"
            />
            <path
              fill="#34A853"
              d="M12 24c3.3 0 6.08-1.09 8.1-2.96l-3.88-3.05c-1.1.74-2.51 1.18-4.22 1.18-3.24 0-5.99-2.19-6.97-5.13H1.03v3.14C3.04 21.18 7.21 24 12 24Z"
            />
            <path
              fill="#FBBC05"
              d="M5.03 14.04c-.25-.74-.39-1.54-.39-2.37s.14-1.63.39-2.37V6.16H1.03C.37 7.47 0 8.95 0 10.67c0 1.72.37 3.2 1.03 4.51l4-1.14Z"
            />
            <path
              fill="#EA4335"
              d="M12 4.75c1.8 0 3.41.62 4.68 1.83l3.51-3.51C18.07 1.09 15.29 0 12 0 7.21 0 3.04 2.82 1.03 6.84l4 3.14c.98-2.94 3.73-5.23 6.97-5.23Z"
            />
          </svg>
        }
      >
        {loading ? "Opening Google…" : label}
      </Button>
      {slow && loading && (
        <div className="flex items-center justify-between gap-3 text-sm">
          <span role="status">Still connecting to EvidenceLedger…</span>
          <button type="button" className="min-h-11 underline" onClick={cancel}>Cancel</button>
        </div>
      )}
      {oauthEnabled === false ? (
        <p className="text-center font-mono text-[11px] text-[#a5a5a5]">
          Google sign-in is currently unavailable.
        </p>
      ) : null}
    </div>
  );
}
