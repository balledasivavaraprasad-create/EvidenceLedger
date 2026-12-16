import { ArrowRight, CheckCircle2, MailCheck, RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { useAnnouncer } from "@/components/ui/LiveAnnouncer";
import { authApi } from "@/lib/api/auth";
import { ApiClientError } from "@/lib/api/client";
import { useOptionalAuth } from "@/lib/auth/AuthContext";

interface VerifyLocationState {
  email?: string;
  username?: string;
  deliveryStatus?: "sent" | "dev_fallback" | "smtp_error";
  deliveryNote?: string;
  debugToken?: string;
}

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const auth = useOptionalAuth();
  const { announce } = useAnnouncer();

  const state = (location.state as VerifyLocationState | null) ?? null;
  const queryToken = searchParams.get("token") ?? "";

  const [token, setToken] = useState(queryToken || state?.debugToken || "");
  const [resendEmail, setResendEmail] = useState(state?.email ?? "");
  const [verifying, setVerifying] = useState(false);
  const [resending, setResending] = useState(false);
  const [verifiedEmail, setVerifiedEmail] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [infoNotice, setInfoNotice] = useState<string | null>(null);

  const runVerification = async (tok: string) => {
    const trimmed = tok.trim();
    if (!trimmed) {
      setError("Paste the verification token from your email.");
      return;
    }
    setVerifying(true);
    setError(null);
    try {
      const user = await authApi.verifyEmail(trimmed);
      auth?.setAuthenticatedUser(user);
      setVerifiedEmail(user.email);
      announce("Email verified successfully. Your workspace session is ready.", "polite");
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.detail : "Verification token is invalid or expired.",
      );
      announce("Email verification failed", "assertive");
    } finally {
      setVerifying(false);
    }
  };

  useEffect(() => {
    if (queryToken) {
      void runVerification(queryToken);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [queryToken]);

  const handleResend = async () => {
    const trimmedEmail = resendEmail.trim();
    if (!trimmedEmail) {
      setError("Enter your registered email address to request a fresh verification link.");
      return;
    }
    setResending(true);
    setError(null);
    setInfoNotice(null);
    try {
      const res = await authApi.resendVerification(trimmedEmail);
      setInfoNotice(res.message);
      if (res.debug_reset_token) {
        setToken(res.debug_reset_token);
      }
      announce("Verification request processed", "polite");
    } catch (err) {
      setError(err instanceof ApiClientError ? err.detail : "Unable to resend verification email.");
    } finally {
      setResending(false);
    }
  };

  if (verifiedEmail) {
    return (
      <AuthShell
        eyebrow="Researcher Onboarding · Verified"
        title="Email identity confirmed."
        subtitle="Sign in with your password to continue into workspace setup and optional 2FA authenticator enrolment."
      >
        <div className="space-y-5">
          <div className="flex items-start gap-3 rounded-xl border border-[#10B981]/30 bg-[#064E3B]/25 p-4">
            <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#34D399]" aria-hidden="true" />
            <div className="space-y-1">
              <p className="font-sans text-sm font-semibold text-[#ECFDF5]">
                Verification complete
              </p>
              <p className="font-sans text-xs text-[#A7F3D0]">
                {verifiedEmail} is now verified and active for EvidenceLedger sign-in.
              </p>
            </div>
          </div>

          <Button
            type="button"
            variant="obsidian"
            size="lg"
            rightIcon={<ArrowRight className="h-4 w-4" />}
            onClick={() => navigate("/app", { replace: true })}
            className="w-full"
          >
            Enter Research Workspace
          </Button>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      eyebrow="Researcher Onboarding · Step 02"
      title="Verify your email address."
      subtitle="Accounts remain pending until your verification token is confirmed. Never skip verification for active research access."
      footer={
        <p>
          Already verified?{" "}
          <Link
            to="/auth/sign-in"
            className="font-medium text-[#e28d63] underline-offset-4 hover:underline"
          >
            Go to sign in
          </Link>
        </p>
      }
    >
      <div className="space-y-6">
        <div className="flex items-start gap-3 rounded-xl border border-[#e28d63]/25 bg-[#653016]/20 p-4">
          <MailCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#e28d63]" aria-hidden="true" />
          <div className="space-y-1 font-sans text-xs text-[#f8e5db]">
            <p className="font-semibold">
              {state?.email
                ? `Verification pending for ${state.email}`
                : "Enter your email verification token"}
            </p>
            <p className="text-[#f4d2c1]/85">
              {state?.deliveryNote ||
                "Open the verification link sent to your inbox, or click Verify Email Address below."}
            </p>
            {state?.debugToken ? (
              <p className="mt-2 rounded bg-black/35 px-2.5 py-1.5 font-mono text-[11px] text-[#ecb499]">
                Local dev/test token pre-filled below — click Verify Email Address to sign right in.
              </p>
            ) : null}
          </div>
        </div>

        {error ? (
          <div
            role="alert"
            className="rounded-lg border border-[#EF4444]/40 bg-[#991B1B]/25 px-4 py-3 font-sans text-xs text-[#FECACA]"
          >
            {error}
          </div>
        ) : null}

        {infoNotice ? (
          <div
            role="status"
            className="rounded-lg border border-[#10B981]/35 bg-[#064E3B]/25 px-4 py-3 font-sans text-xs text-[#A7F3D0]"
          >
            {infoNotice}
          </div>
        ) : null}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void runVerification(token);
          }}
          className="space-y-4"
        >
          <FormField
            label="Verification token"
            required
            tone="obsidian"
            hint="Single-use token valid for 24 hours."
          >
            {(a11y) => (
              <input
                {...a11y}
                type="text"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="Paste verification token"
                spellCheck={false}
                className={`${inputClassName("obsidian", Boolean(error))} font-mono`}
              />
            )}
          </FormField>

          <Button
            type="submit"
            variant="obsidian"
            size="lg"
            loading={verifying}
            className="w-full"
          >
            Verify Email Address
          </Button>
        </form>

        <div className="space-y-3 border-t border-white/10 pt-5">
          <FormField
            label="Need a fresh token?"
            tone="obsidian"
            hint="Resends only if the email exists and is still unverified."
          >
            {(a11y) => (
              <div className="flex flex-col gap-2 sm:flex-row">
                <input
                  {...a11y}
                  type="email"
                  value={resendEmail}
                  onChange={(e) => setResendEmail(e.target.value)}
                  placeholder="ada@lab.org"
                  className={inputClassName("obsidian")}
                />
                <Button
                  type="button"
                  variant="secondary"
                  size="md"
                  loading={resending}
                  leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
                  onClick={() => {
                    void handleResend();
                  }}
                  className="shrink-0 bg-[#27221c]! text-[#F4F2ED]! border-white/16! hover:bg-[#342d25]!"
                >
                  Resend Link
                </Button>
              </div>
            )}
          </FormField>
        </div>
      </div>
    </AuthShell>
  );
}
