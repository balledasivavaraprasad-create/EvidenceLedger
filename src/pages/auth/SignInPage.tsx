import { prefetchSignUp } from "@/lib/auth/signUpRoute";
import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { GoogleSignInButton } from "@/components/auth/GoogleSignInButton";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { useAnnouncer } from "@/components/ui/LiveAnnouncer";
import { PasswordField } from "@/components/ui/PasswordField";
import { ApiClientError } from "@/lib/api/client";
import { useAuth } from "@/lib/auth/AuthContext";
import { signInSchema, type SignInFormValues } from "@/lib/validation/authSchemas";

const REMEMBERED_IDENTIFIER_KEY = "el_remembered_identifier";

interface SignInLocationState {
  from?: string;
  prefillIdentifier?: string;
}

export function SignInPage() {
  const { login, status, sessionExpiredNotice, clearSessionNotice } = useAuth();
  const navigate = useNavigate();
  useEffect(() => { const timer = window.setTimeout(prefetchSignUp, 700); return () => window.clearTimeout(timer); }, []);
  const location = useLocation();
  const { announce } = useAnnouncer();
  const state = (location.state as SignInLocationState | null) ?? null;

  const [serverError, setServerError] = useState<string | null>(null);
  const [needsVerificationLink, setNeedsVerificationLink] = useState(false);
  const [unverifiedIdentifier, setUnverifiedIdentifier] = useState("");
  const [resendingVerification, setResendingVerification] = useState(false);

  const savedIdentifier =
    state?.prefillIdentifier ??
    (typeof window !== "undefined" ? window.localStorage.getItem(REMEMBERED_IDENTIFIER_KEY) ?? "" : "");

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<SignInFormValues>({
    resolver: zodResolver(signInSchema),
    mode: "onTouched",
    defaultValues: {
      identifier: savedIdentifier,
      password: "",
      rememberIdentifier: Boolean(savedIdentifier),
    },
  });

  useEffect(() => {
    if (status === "authenticated") {
      navigate(state?.from || "/app", { replace: true });
    }
  }, [status, navigate, state?.from]);

  const onSubmit = async (values: SignInFormValues) => {
    setServerError(null);
    setNeedsVerificationLink(false);
    clearSessionNotice();

    const identifier = values.identifier.trim();
    if (typeof window !== "undefined") {
      if (values.rememberIdentifier) {
        window.localStorage.setItem(REMEMBERED_IDENTIFIER_KEY, identifier);
      } else {
        window.localStorage.removeItem(REMEMBERED_IDENTIFIER_KEY);
      }
    }

    try {
      const outcome = await login(identifier, values.password);
      if (outcome.mfaRequired) {
        announce("Two-factor authentication required", "polite");
        navigate("/auth/two-factor", {
          replace: true,
          state: { from: state?.from || "/app" },
        });
        return;
      }
      announce("Signed in to EvidenceLedger", "polite");
      navigate(state?.from || "/app", { replace: true });
    } catch (err) {
      if (err instanceof ApiClientError) {
        setServerError(err.detail);
        if (err.status === 403 && err.detail.toLowerCase().includes("verified")) {
          setNeedsVerificationLink(true);
          setUnverifiedIdentifier(identifier);
        }
      } else {
        setServerError("Unable to sign in right now. Please try again.");
      }
      announce("Sign in failed", "assertive");
    }
  };

  return (
    <AuthShell
      eyebrow="Researcher Access"
      title="Sign in to EvidenceLedger."
      subtitle="Open your research projects, PICO syntheses, condition-matched comparisons, and watchlists."
      footer={
        <p>
          New to EvidenceLedger?{" "}
          <Link
            to="/auth/sign-up"
            onPointerEnter={prefetchSignUp} onFocus={prefetchSignUp} onPointerDown={prefetchSignUp}
            className="font-medium text-[#9c9c9c] underline-offset-4 hover:underline"
          >
            Create a researcher account
          </Link>
        </p>
      }
    >
      <div className="space-y-6">
        <GoogleSignInButton onError={(msg) => setServerError(msg)} />

        <div className="relative flex items-center" aria-hidden="true">
          <div className="w-full border-t border-white/12" />
          <span className="shrink-0 px-3 font-mono text-[11px] uppercase tracking-[0.12em] text-[#999999]">
            Or sign in with credentials
          </span>
          <div className="w-full border-t border-white/12" />
        </div>

        {sessionExpiredNotice ? (
          <div
            role="status"
            className="rounded-lg border border-[#F59E0B]/35 bg-[#78350F]/25 px-4 py-3 font-sans text-xs text-[#FDE68A]"
          >
            {sessionExpiredNotice}
          </div>
        ) : null}

        {serverError ? (
          <div
            role="alert"
            className="space-y-2 rounded-lg border border-[#EF4444]/40 bg-[#991B1B]/25 px-4 py-3 font-sans text-xs text-[#FECACA]"
          >
            <p>{serverError}</p>
            {needsVerificationLink ? (
              <div className="flex flex-wrap items-center gap-3 pt-1">
                <button
                  type="button"
                  disabled={resendingVerification}
                  onClick={() => {
                    void (async () => {
                      setResendingVerification(true);
                      try {
                        const { authApi } = await import("@/lib/api/auth");
                        const res = await authApi.resendVerification(unverifiedIdentifier);
                        navigate("/auth/verify-email", {
                          state: {
                            email: unverifiedIdentifier.includes("@")
                              ? unverifiedIdentifier
                              : undefined,
                            deliveryNote: res.message,
                            debugToken: res.debug_reset_token ?? undefined,
                          },
                        });
                      } finally {
                        setResendingVerification(false);
                      }
                    })();
                  }}
                  className="inline-flex font-medium text-[#bebebe] underline underline-offset-4 hover:text-white disabled:opacity-60"
                >
                  {resendingVerification
                    ? "Sending verification email…"
                    : "Send verification link & verify now →"}
                </button>
              </div>
            ) : null}
          </div>
        ) : null}

        <form
          noValidate
          onSubmit={(e) => {
            void handleSubmit(onSubmit)(e);
          }}
          className="space-y-4"
        >
          <FormField
            label="Email address or @username"
            required
            tone="obsidian"
            error={errors.identifier?.message}
          >
            {(a11y) => (
              <input
                {...a11y}
                {...register("identifier")}
                type="text"
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                placeholder="ada@lab.org or ada_lovelace"
                className={inputClassName("obsidian", Boolean(errors.identifier))}
              />
            )}
          </FormField>

          <PasswordField
            label="Password"
            required
            tone="obsidian"
            autoComplete="current-password"
            placeholder="Enter password"
            error={errors.password?.message}
            {...register("password")}
          />

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <label className="inline-flex cursor-pointer items-center gap-2 font-sans text-xs text-[#cfcfcf]">
              <input
                type="checkbox"
                {...register("rememberIdentifier")}
                className="h-4 w-4 rounded border-white/25 bg-[#0f0f0f] accent-[#606060]"
              />
              <span>Remember email or handle on this device</span>
            </label>

            <Link
              to="/auth/recover-account"
              className="font-sans text-xs font-medium text-[#9c9c9c] underline-offset-4 hover:underline"
            >
              Forgot password?
            </Link>
          </div>

          <div className="pt-2">
            <Button
              type="submit"
              variant="obsidian"
              size="lg"
              loading={isSubmitting}
              className="w-full"
            >
              Sign In
            </Button>
          </div>
        </form>
      </div>
    </AuthShell>
  );
}
