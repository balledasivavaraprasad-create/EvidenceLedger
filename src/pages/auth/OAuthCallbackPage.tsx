import { zodResolver } from "@hookform/resolvers/zod";
import { CheckCircle2, Loader2, ShieldAlert, XCircle } from "@/components/icons";
import { useEffect, useRef, useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { routeLoaders } from "@/lib/navigation/routes";
import { authApi } from "@/lib/api/auth";
import { ApiClientError } from "@/lib/api/client";
import { useAuth } from "@/lib/auth/AuthContext";
import { useUsernameAvailability } from "@/lib/auth/useUsernameAvailability";
import {
  normalizeUsernameInput,
  onboardingUsernameSchema,
  type OnboardingUsernameValues,
} from "@/lib/validation/authSchemas";

export function OAuthCallbackPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { setAuthenticatedUser, setPendingMfa } = useAuth();

  const exchangedRef = useRef(false);
  const [phase, setPhase] = useState<"exchanging" | "onboarding" | "error">("exchanging");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [onboardingToken, setOnboardingToken] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    setValue,
    control,
    formState: { errors, isSubmitting },
  } = useForm<OnboardingUsernameValues>({
    resolver: zodResolver(onboardingUsernameSchema),
    mode: "onTouched",
    defaultValues: { username: "" },
  });

  const watchedUsername = useWatch({ control, name: "username" }) ?? "";
  const usernameCheck = useUsernameAvailability(watchedUsername);

  useEffect(() => {
    if (exchangedRef.current) return;
    exchangedRef.current = true;

    const oauthError = searchParams.get("error");
    if (oauthError) {
      setPhase("error");
      setErrorMessage(
        oauthError === "access_denied"
          ? "Google sign-in was cancelled before completing authorization."
          : `Google sign-in failed (${oauthError}).`,
      );
      return;
    }

    const code = searchParams.get("code");
    const state = searchParams.get("state");
    if (!code || !state) {
      setPhase("error");
      setErrorMessage("Missing authorization code or state parameter in OAuth callback.");
      return;
    }

    void (async () => {
      try {
        const exchange = authApi.exchangeGoogleOAuth(code, state);
        const connection = (navigator as Navigator & { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
        if (!connection?.saveData && !connection?.effectiveType?.includes("2g")) {
          void routeLoaders.DashboardPage.load().catch(() => undefined);
        }
        const res = await exchange;
        if (res.status === "authenticated" && res.user) {
          setAuthenticatedUser(res.user);
          navigate("/app", { replace: true });
          return;
        }
        if (res.status === "mfa_required" && res.challenge_token) {
          setPendingMfa(res.challenge_token);
          navigate("/auth/two-factor", { replace: true });
          return;
        }
        if (res.status === "onboarding_required" && res.onboarding_token) {
          setOnboardingToken(res.onboarding_token);
          if (res.suggested_username) {
            setValue("username", res.suggested_username);
          }
          setPhase("onboarding");
          return;
        }
        setPhase("error");
        setErrorMessage("Unexpected response returned from OAuth callback.");
      } catch (err) {
        setPhase("error");
        setErrorMessage(
          err instanceof ApiClientError
            ? err.detail
            : "Could not complete Google OAuth handshake.",
        );
      }
    })();
  }, [searchParams, navigate, setAuthenticatedUser, setPendingMfa, setValue]);

  const onFinishOnboarding = async (values: OnboardingUsernameValues) => {
    if (!onboardingToken) return;
    setSubmitError(null);
    if (usernameCheck.status === "unavailable") {
      setSubmitError(usernameCheck.message);
      return;
    }
    try {
      const res = await authApi.completeGoogleOnboarding(
        onboardingToken,
        normalizeUsernameInput(values.username),
      );
      const user = res.user ?? (await authApi.getMe());
      setAuthenticatedUser(user);
      navigate("/app", { replace: true });
    } catch (err) {
      setSubmitError(
        err instanceof ApiClientError ? err.detail : "Could not complete handle selection.",
      );
    }
  };

  if (phase === "exchanging") {
    return (
      <AuthShell
        eyebrow="Google OAuth"
        title="Completing secure sign-in…"
        subtitle="Verifying authorization state with EvidenceLedger backend."
      >
        <div className="flex flex-col items-center justify-center gap-3 py-10 text-center">
          <Loader2 className="h-7 w-7 animate-spin text-[#9c9c9c]" aria-hidden="true" />
          <p className="font-sans text-sm text-[#dcdcdc]">Exchanging OAuth authorization code…</p>
        </div>
      </AuthShell>
    );
  }

  if (phase === "error") {
    return (
      <AuthShell
        eyebrow="Google OAuth"
        title="Sign-in interrupted."
        subtitle="No partial session was stored."
      >
        <div className="space-y-5">
          <div className="flex items-start gap-3 rounded-xl border border-[#EF4444]/40 bg-[#991B1B]/25 p-4">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[#FCA5A5]" aria-hidden="true" />
            <p className="font-sans text-xs text-[#FECACA]">{errorMessage}</p>
          </div>
          <Link
            to="/auth/sign-in"
            className="inline-flex w-full items-center justify-center rounded-lg bg-[#F4F2ED] px-4 py-3 font-sans text-sm font-medium text-[#0b0b0b] hover:bg-[#9c9c9c]"
          >
            Back to Sign In
          </Link>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      eyebrow="Google OAuth · Final Step"
      title="Choose your unique @handle."
      subtitle="Pick a @handle for your workspace and saved research runs."
    >
      <form
        noValidate
        onSubmit={(e) => {
          void handleSubmit(onFinishOnboarding)(e);
        }}
        className="space-y-5"
      >
        {submitError ? (
          <div
            role="alert"
            className="rounded-lg border border-[#EF4444]/40 bg-[#991B1B]/25 px-4 py-3 font-sans text-xs text-[#FECACA]"
          >
            {submitError}
          </div>
        ) : null}

        <FormField
          label="Unique handle"
          required
          tone="obsidian"
          error={
            errors.username?.message ??
            (usernameCheck.status === "unavailable" ? usernameCheck.message : undefined)
          }
          labelExtra={
            usernameCheck.status === "checking" ? (
              <span className="font-mono text-[11px] text-[#a5a5a5]">Checking…</span>
            ) : usernameCheck.status === "available" ? (
              <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[#34D399]">
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                {usernameCheck.message}
              </span>
            ) : usernameCheck.status === "unavailable" ? (
              <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[#FCA5A5]">
                <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                Taken
              </span>
            ) : null
          }
          hint="3-30 lowercase characters (letters, digits, '.', '_', '-')."
        >
          {(a11y) => (
            <div className="relative">
              <span
                aria-hidden="true"
                className="pointer-events-none absolute inset-y-0 left-3.5 flex items-center font-mono text-sm text-[#888888]"
              >
                @
              </span>
              <input
                {...a11y}
                {...register("username")}
                type="text"
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                className={`${inputClassName("obsidian", Boolean(errors.username))} pl-8 font-mono`}
              />
            </div>
          )}
        </FormField>

        <Button type="submit" variant="obsidian" size="lg" loading={isSubmitting} className="w-full">
          Finish Account Setup
        </Button>
      </form>
    </AuthShell>
  );
}
