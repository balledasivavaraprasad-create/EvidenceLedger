import { CheckCircle2, Copy, KeyRound, LogOut, ShieldAlert, ShieldCheck } from "@/components/icons";
import QRCode from "qrcode";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { PasswordField } from "@/components/ui/PasswordField";
import { SegmentedOtpInput } from "@/components/ui/SegmentedOtpInput";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { authApi } from "@/lib/api/auth";
import { ApiClientError } from "@/lib/api/client";
import { useAuth } from "@/lib/auth/AuthContext";

export function SecuritySettingsPage() {
  const { user, refreshUser, logoutAll } = useAuth();
  const navigate = useNavigate();

  // TOTP Enrolment State
  const [setupSecret, setSetupSecret] = useState<string | null>(null);
  const [qrDataUrl, setQrDataUrl] = useState<string | null>(null);
  const [enrolCode, setEnrolCode] = useState("");
  const [backupCodes, setBackupCodes] = useState<string[] | null>(null);
  const [copiedSecret, setCopiedSecret] = useState(false);
  const [mfaLoading, setMfaLoading] = useState(false);
  const [mfaError, setMfaError] = useState<string | null>(null);

  // Disable 2FA State
  const [disablePassword, setDisablePassword] = useState("");
  const [disableCode, setDisableCode] = useState("");

  // Password Change State
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [pwLoading, setPwLoading] = useState(false);
  const [pwMessage, setPwMessage] = useState<string | null>(null);
  const [pwError, setPwError] = useState<string | null>(null);

  const handleStartMfaSetup = async () => {
    setMfaError(null);
    setBackupCodes(null);
    setMfaLoading(true);
    try {
      const setup = await authApi.setupMfa();
      const dataUrl = await QRCode.toDataURL(setup.otpauth_uri, {
        width: 200,
        margin: 1,
        color: { dark: "#131313", light: "#FFFFFF" },
      });
      setSetupSecret(setup.secret);
      setQrDataUrl(dataUrl);
    } catch (err) {
      setMfaError(err instanceof ApiClientError ? err.detail : "Could not initialize 2FA setup.");
    } finally {
      setMfaLoading(false);
    }
  };

  const handleConfirmMfa = async (e: React.FormEvent) => {
    e.preventDefault();
    if (enrolCode.trim().length !== 6) {
      setMfaError("Enter the 6-digit code from your authenticator app.");
      return;
    }
    setMfaLoading(true);
    setMfaError(null);
    try {
      const confirmed = await authApi.confirmMfa(enrolCode.trim());
      setBackupCodes(confirmed.backup_codes);
      setSetupSecret(null);
      setQrDataUrl(null);
      setEnrolCode("");
      await refreshUser();
    } catch (err) {
      setMfaError(err instanceof ApiClientError ? err.detail : "Invalid verification code.");
    } finally {
      setMfaLoading(false);
    }
  };

  const handleDisableMfa = async (e: React.FormEvent) => {
    e.preventDefault();
    setMfaLoading(true);
    setMfaError(null);
    try {
      await authApi.disableMfa(disablePassword, disableCode.trim());
      setDisablePassword("");
      setDisableCode("");
      setBackupCodes(null);
      await refreshUser();
    } catch (err) {
      setMfaError(
        err instanceof ApiClientError ? err.detail : "Could not disable two-factor security.",
      );
    } finally {
      setMfaLoading(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwError(null);
    setPwMessage(null);
    if (newPassword.length < 10) {
      setPwError("New password must be at least 10 characters.");
      return;
    }
    setPwLoading(true);
    try {
      const res = await authApi.changePassword(currentPassword, newPassword);
      setCurrentPassword("");
      setNewPassword("");
      setPwMessage(res.message);
    } catch (err) {
      setPwError(err instanceof ApiClientError ? err.detail : "Could not update password.");
    } finally {
      setPwLoading(false);
    }
  };

  const handleLogoutAll = async () => {
    await logoutAll();
    navigate("/auth/sign-in", { replace: true });
  };

  return (
    <div className="max-w-3xl space-y-8">
      <div>
        <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#606060] uppercase">
          Account Security
        </p>
        <h1 className="mt-1 font-sans text-2xl font-semibold tracking-[-0.025em] text-[#131313]">
          Two-Factor Authentication &amp; Sessions
        </h1>
      </div>

      {/* Section 1: TOTP Two-Factor Authentication */}
      <section className="rounded-2xl border border-[#131313]/12 bg-white p-6 space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-[#606060]" aria-hidden="true" />
              <h2 className="font-sans text-base font-semibold text-[#131313]">
                Authenticator App (TOTP 2FA)
              </h2>
            </div>
            <p className="font-sans text-xs text-[#565656]">
              Protect research sessions with time-based one-time codes and single-use backup codes.
            </p>
          </div>

          <StatusBadge tone={user?.totp_enabled ? "jade" : "amber"}>
            {user?.totp_enabled ? "Enabled" : "Not Enabled"}
          </StatusBadge>
        </div>

        {mfaError ? (
          <p
            role="alert"
            className="rounded-lg border border-[#B91C1C]/30 bg-[#FEF2F2] px-4 py-2.5 font-sans text-xs text-[#991B1B]"
          >
            {mfaError}
          </p>
        ) : null}

        {backupCodes ? (
          <div className="space-y-3 rounded-xl border border-[#1B7F5C]/35 bg-[#ECFDF5] p-5">
            <div className="flex items-start gap-2.5">
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#1B7F5C]" aria-hidden="true" />
              <div>
                <p className="font-sans text-sm font-semibold text-[#146448]">
                  Two-factor authentication is now active
                </p>
                <p className="mt-0.5 font-sans text-xs text-[#166534]">
                  Store these single-use backup recovery codes safely now. They will not be shown
                  again.
                </p>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              {backupCodes.map((c) => (
                <code
                  key={c}
                  className="rounded-md border border-[#1B7F5C]/25 bg-white px-2.5 py-1.5 text-center font-mono text-xs font-semibold text-[#131313]"
                >
                  {c}
                </code>
              ))}
            </div>
          </div>
        ) : null}

        {!user?.totp_enabled ? (
          setupSecret && qrDataUrl ? (
            <div className="grid grid-cols-1 gap-6 rounded-xl border border-[#131313]/12 bg-[#FAF9F5] p-5 sm:grid-cols-12 sm:items-center">
              <div className="flex flex-col items-center space-y-2 sm:col-span-4">
                <img
                  src={qrDataUrl}
                  alt="Scan this QR code with your authenticator app"
                  className="h-44 w-44 rounded-lg border border-[#131313]/12 bg-white p-2"
                />
                <button
                  type="button"
                  onClick={() => {
                    void navigator.clipboard?.writeText(setupSecret);
                    setCopiedSecret(true);
                  }}
                  className="inline-flex items-center gap-1 font-mono text-[11px] text-[#606060] hover:underline"
                >
                  <Copy className="h-3 w-3" aria-hidden="true" />
                  <span>{copiedSecret ? "Copied setup key" : "Copy manual setup key"}</span>
                </button>
              </div>

              <form
                onSubmit={(e) => {
                  void handleConfirmMfa(e);
                }}
                className="space-y-4 sm:col-span-8"
              >
                <SegmentedOtpInput
                  mode="totp"
                  tone="light"
                  value={enrolCode}
                  onChange={setEnrolCode}
                  label="Verify 6-digit code from authenticator app"
                  disabled={mfaLoading}
                />
                <div className="flex flex-wrap gap-2">
                  <Button type="submit" variant="cobalt" loading={mfaLoading}>
                    Verify &amp; Activate 2FA
                  </Button>
                  <Button
                    type="button"
                    variant="secondary"
                    onClick={() => {
                      setSetupSecret(null);
                      setQrDataUrl(null);
                      setEnrolCode("");
                    }}
                  >
                    Cancel
                  </Button>
                </div>
              </form>
            </div>
          ) : (
            <Button
              type="button"
              variant="cobalt"
              loading={mfaLoading}
              leftIcon={<KeyRound className="h-4 w-4" />}
              onClick={() => {
                void handleStartMfaSetup();
              }}
            >
              Enroll Authenticator App (QR Setup)
            </Button>
          )
        ) : (
          <form
            onSubmit={(e) => {
              void handleDisableMfa(e);
            }}
            className="space-y-4 rounded-xl border border-[#B45309]/25 bg-[#FFFBEB]/60 p-4"
          >
            <div className="flex items-center gap-2 font-sans text-xs font-semibold text-[#92400E]">
              <ShieldAlert className="h-4 w-4" aria-hidden="true" />
              <span>Disable Two-Factor Authentication</span>
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <PasswordField
                label="Current password"
                tone="light"
                value={disablePassword}
                onChange={(e) => setDisablePassword(e.target.value)}
                required
              />
              <SegmentedOtpInput
                mode="totp"
                tone="light"
                label="Current 6-digit authenticator code"
                value={disableCode}
                onChange={setDisableCode}
              />
            </div>
            <Button type="submit" variant="danger" size="sm" loading={mfaLoading}>
              Disable 2FA
            </Button>
          </form>
        )}
      </section>

      {/* Section 2: Password Rotation */}
      <section className="rounded-2xl border border-[#131313]/12 bg-white p-6 space-y-4">
        <h2 className="font-sans text-base font-semibold text-[#131313]">Change Password</h2>
        {pwMessage ? (
          <p
            role="status"
            className="rounded-lg border border-[#1B7F5C]/30 bg-[#ECFDF5] px-4 py-2.5 font-sans text-xs text-[#146448]"
          >
            {pwMessage}
          </p>
        ) : null}
        {pwError ? (
          <p
            role="alert"
            className="rounded-lg border border-[#B91C1C]/30 bg-[#FEF2F2] px-4 py-2.5 font-sans text-xs text-[#991B1B]"
          >
            {pwError}
          </p>
        ) : null}
        <form
          onSubmit={(e) => {
            void handleChangePassword(e);
          }}
          className="space-y-4"
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <PasswordField
              label="Current password"
              tone="light"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
            />
            <PasswordField
              label="New password"
              tone="light"
              autoComplete="new-password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
            />
          </div>
          <Button type="submit" variant="primary" loading={pwLoading}>
            Update Password &amp; Revoke Sibling Sessions
          </Button>
        </form>
      </section>

      {/* Section 3: Active Sessions */}
      <section className="rounded-2xl border border-[#B91C1C]/20 bg-white p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-sans text-base font-semibold text-[#131313]">Revoke All Sessions</h2>
          <p className="font-sans text-xs text-[#565656]">
            Immediately sign out from all browsers and invalidate all active refresh tokens.
          </p>
        </div>
        <Button
          type="button"
          variant="danger"
          leftIcon={<LogOut className="h-4 w-4" />}
          onClick={() => {
            void handleLogoutAll();
          }}
        >
          Log Out All Devices
        </Button>
      </section>
    </div>
  );
}
