import { zodResolver } from "@hookform/resolvers/zod";
import { Mail } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { authApi } from "@/lib/api/auth";
import { ApiClientError } from "@/lib/api/client";
import { recoverAccountSchema, type RecoverAccountValues } from "@/lib/validation/authSchemas";

export function RecoverAccountPage() {
  const navigate = useNavigate();
  const [submittedMessage, setSubmittedMessage] = useState<string | null>(null);
  const [debugToken, setDebugToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RecoverAccountValues>({
    resolver: zodResolver(recoverAccountSchema),
    mode: "onTouched",
  });

  const onSubmit = async (values: RecoverAccountValues) => {
    setError(null);
    try {
      const res = await authApi.recoverAccount(values.email.trim());
      setSubmittedMessage(res.message);
      setDebugToken(res.debug_reset_token ?? null);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.detail : "Unable to process recovery request.");
    }
  };

  return (
    <AuthShell
      eyebrow="Account Recovery"
      title="Reset your password."
      subtitle="Enter the email registered to your EvidenceLedger account. We never disclose whether an address exists."
      footer={
        <p>
          Remembered your password?{" "}
          <Link
            to="/auth/sign-in"
            className="font-medium text-[#e28d63] underline-offset-4 hover:underline"
          >
            Back to sign in
          </Link>
        </p>
      }
    >
      {submittedMessage ? (
        <div className="space-y-5">
          <div className="flex items-start gap-3 rounded-xl border border-[#e28d63]/30 bg-[#653016]/20 p-4">
            <Mail className="mt-0.5 h-5 w-5 shrink-0 text-[#e28d63]" aria-hidden="true" />
            <div className="space-y-1.5 font-sans text-xs text-[#f8e5db]">
              <p className="font-semibold">Check your inbox</p>
              <p className="text-[#f4d2c1]/90">{submittedMessage}</p>
            </div>
          </div>

          <Button
            type="button"
            variant="obsidian"
            size="lg"
            onClick={() =>
              navigate("/auth/reset-password", {
                state: { debugToken: debugToken ?? undefined },
              })
            }
            className="w-full"
          >
            Enter Recovery Token &amp; New Password
          </Button>
        </div>
      ) : (
        <form
          noValidate
          onSubmit={(e) => {
            void handleSubmit(onSubmit)(e);
          }}
          className="space-y-4"
        >
          {error ? (
            <div
              role="alert"
              className="rounded-lg border border-[#EF4444]/40 bg-[#991B1B]/25 px-4 py-3 font-sans text-xs text-[#FECACA]"
            >
              {error}
            </div>
          ) : null}

          <FormField
            label="Registered email address"
            required
            tone="obsidian"
            error={errors.email?.message}
          >
            {(a11y) => (
              <input
                {...a11y}
                {...register("email")}
                type="email"
                autoComplete="email"
                placeholder="ada@lab.org"
                className={inputClassName("obsidian", Boolean(errors.email))}
              />
            )}
          </FormField>

          <Button type="submit" variant="obsidian" size="lg" loading={isSubmitting} className="w-full">
            Send Recovery Instructions
          </Button>
        </form>
      )}
    </AuthShell>
  );
}
