import { useState } from "react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { authApi } from "@/lib/api/auth";
import { ApiClientError } from "@/lib/api/client";
import { useAuth } from "@/lib/auth/AuthContext";

export function AccountSettingsPage() {
  const { user, setAuthenticatedUser } = useAuth();
  const [firstName, setFirstName] = useState(user?.first_name ?? "");
  const [lastName, setLastName] = useState(user?.last_name ?? "");
  const [saving, setSaving] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!firstName.trim() || !lastName.trim()) {
      setError("Both first name and last name are required.");
      return;
    }
    setSaving(true);
    setError(null);
    setStatusMessage(null);
    try {
      const updated = await authApi.updateProfile(firstName.trim(), lastName.trim());
      setAuthenticatedUser(updated);
      setStatusMessage("Profile details updated.");
    } catch (err) {
      setError(err instanceof ApiClientError ? err.detail : "Could not update profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#606060] uppercase">
          Account Preferences
        </p>
        <h1 className="mt-1 font-sans text-2xl font-semibold tracking-[-0.025em] text-[#131313]">
          Account Settings
        </h1>
      </div>

      <section className="rounded-2xl border border-[#131313]/12 bg-white p-6">
        <form
          onSubmit={(e) => {
            void handleSaveProfile(e);
          }}
          className="space-y-4"
        >
          {statusMessage ? (
            <p
              role="status"
              className="rounded-lg border border-[#1B7F5C]/30 bg-[#ECFDF5] px-4 py-2.5 font-sans text-xs text-[#146448]"
            >
              {statusMessage}
            </p>
          ) : null}
          {error ? (
            <p
              role="alert"
              className="rounded-lg border border-[#B91C1C]/30 bg-[#FEF2F2] px-4 py-2.5 font-sans text-xs text-[#991B1B]"
            >
              {error}
            </p>
          ) : null}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <FormField label="First name" required>
              {(a11y) => (
                <input
                  {...a11y}
                  type="text"
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  className={inputClassName("light")}
                />
              )}
            </FormField>

            <FormField label="Last name" required>
              {(a11y) => (
                <input
                  {...a11y}
                  type="text"
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  className={inputClassName("light")}
                />
              )}
            </FormField>
          </div>

          <FormField
            label="Unique handle (immutable)"
            hint="Normalized unique handle used across audit logs."
          >
            {(a11y) => (
              <input
                {...a11y}
                type="text"
                readOnly
                value={`@${user?.username ?? ""}`}
                className={`${inputClassName("light")} bg-[#F4F2ED]! font-mono text-[#626262]!`}
              />
            )}
          </FormField>

          <FormField label="Primary email">
            {(a11y) => (
              <input
                {...a11y}
                type="email"
                readOnly
                value={user?.email ?? ""}
                className={`${inputClassName("light")} bg-[#F4F2ED]! text-[#626262]!`}
              />
            )}
          </FormField>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <Button type="submit" variant="cobalt" loading={saving}>
              Save Profile
            </Button>
            <Link
              to="/app/settings/security"
              className="font-sans text-xs font-medium text-[#606060] hover:underline"
            >
              Go to Two-Factor &amp; Session Security →
            </Link>
          </div>
        </form>
      </section>
    </div>
  );
}
