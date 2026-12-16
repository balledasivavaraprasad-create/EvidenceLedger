import { KeyRound, ShieldAlert } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { Button } from "@/components/ui/Button";
import { useAnnouncer } from "@/components/ui/LiveAnnouncer";
import { SegmentedOtpInput } from "@/components/ui/SegmentedOtpInput";
import { ApiClientError } from "@/lib/api/client";
import { useAuth } from "@/lib/auth/AuthContext";

interface MfaLocationState {
  from?: string;
}

export function TwoFactorPage() {
  const { pendingMfaChallenge, completeMfa } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const { announce } = useAnnouncer();

  const state = (location.state as MfaLocationState | null) ?? null;
  const [mode, setMode] = useState<"totp" | "recovery">("totp");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!pendingMfaChallenge) {
    return (
      <AuthShell
        eyebrow="Two-Factor Challenge"
        title="Sign in first to verify 2FA."
        subtitle="Two-factor challenges require an active password or OAuth verification step and expire quickly for security."
      >
        <div className="space-y-5">
          <div className="flex items-start gap-3 rounded-xl border border-[#F59E0B]/35 bg-[#78350F]/25 p-4">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[#FBBF24]" aria-hidden="true" />
            <p className="font-sans text-xs leading-relaxed text-[#FDE68A]">
              No active two-factor challenge session was found. Return to sign in to begin a fresh
              challenge.
            </p>
          </div>
          <Link
            to="/auth/sign-in"
            className="inline-flex w-full items-center justify-center rounded-lg bg-[#F4F2ED] px-4 py-3 font-sans text-sm font-medium text-[#0c0b09] transition-colors hover:bg-[#e28d63]"
          >
            Return to Sign In
          </Link>
        </div>
      </AuthShell>
    );
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const trimmed = code.trim();
    if (mode === "totp" && trimmed.length !== 6) {
      setError("Enter all 6 digits from your authenticator app.");
      return;
    }
    if (mode === "recovery" && trimmed.length < 4) {
      setError("Enter a valid backup recovery code.");
      return;
    }

    setSubmitting(true);
    try {
      await completeMfa(trimmed);
      announce("Two-factor authentication verified", "polite");
      navigate(state?.from || "/app", { replace: true });
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.detail
          : "Invalid verification code. Check your authenticator clock or try a backup code.",
      );
      announce("Two-factor verification failed", "assertive");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      eyebrow="Security Gate · 2FA"
      title="Enter two-factor code."
      subtitle={
        pendingMfaChallenge.identifier
          ? `Verifying login attempt for ${pendingMfaChallenge.identifier}. Sessions stay locked until verification completes.`
          : "Enter the 6-digit code from your authenticator app or use one single-use recovery code."
      }
      footer={
        <p>
          Lost both authenticator and recovery codes?{" "}
          <Link
            to="/auth/recover-account"
            className="font-medium text-[#e28d63] underline-offset-4 hover:underline"
          >
            Start account recovery
          </Link>
        </p>
      }
    >
      <form
        onSubmit={(e) => {
          void handleSubmit(e);
        }}
        className="space-y-6"
      >
        <SegmentedOtpInput
          mode={mode}
          value={code}
          onChange={(val) => {
            setCode(val);
            if (error) setError(null);
          }}
          label={mode === "totp" ? "6-digit authenticator code" : "Single-use backup recovery code"}
          error={error ?? undefined}
          tone="obsidian"
          disabled={submitting}
        />

        <Button type="submit" variant="obsidian" size="lg" loading={submitting} className="w-full">
          Verify &amp; Enter Workspace
        </Button>

        <div className="flex items-center justify-between border-t border-white/10 pt-4">
          <button
            type="button"
            onClick={() => {
              setMode((prev) => (prev === "totp" ? "recovery" : "totp"));
              setCode("");
              setError(null);
            }}
            className="inline-flex items-center gap-1.5 font-sans text-xs font-medium text-[#e28d63] hover:text-[#ecb499] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#e28d63]"
          >
            <KeyRound className="h-3.5 w-3.5" aria-hidden="true" />
            <span>
              {mode === "totp" ? "Use a backup recovery code instead" : "Use 6-digit authenticator code"}
            </span>
          </button>

          <Link to="/auth/sign-in" className="font-sans text-xs text-[#b1a394] hover:text-white">
            Cancel sign-in
          </Link>
        </div>
      </form>
    </AuthShell>
  );
}
