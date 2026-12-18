import { zodResolver } from "@hookform/resolvers/zod";
import { CheckCircle2 } from "@/components/icons";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { PasswordField } from "@/components/ui/PasswordField";
import { authApi } from "@/lib/api/auth";
import { ApiClientError } from "@/lib/api/client";
import { resetPasswordSchema, type ResetPasswordValues } from "@/lib/validation/authSchemas";

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();

  const stateToken = (location.state as { debugToken?: string } | null)?.debugToken;
  const queryToken = searchParams.get("token") ?? "";

  const [serverError, setServerError] = useState<string | null>(null);
  const [doneMessage, setDoneMessage] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ResetPasswordValues>({
    resolver: zodResolver(resetPasswordSchema),
    mode: "onTouched",
    defaultValues: {
      token: queryToken || stateToken || "",
      newPassword: "",
      confirmPassword: "",
    },
  });

  const onSubmit = async (values: ResetPasswordValues) => {
    setServerError(null);
    try {
      const res = await authApi.resetPassword(values.token.trim(), values.newPassword);
      reset({ token: "", newPassword: "", confirmPassword: "" });
      setDoneMessage(res.message);
    } catch (err) {
      setServerError(
        err instanceof ApiClientError ? err.detail : "Reset token is invalid or expired.",
      );
    }
  };

  if (doneMessage) {
    return (
      <AuthShell
        eyebrow="Account Recovery · Complete"
        title="Password updated."
        subtitle="Your password has been updated and all earlier sessions have been signed out."
      >
        <div className="space-y-5">
          <div className="flex items-start gap-3 rounded-xl border border-[#10B981]/30 bg-[#064E3B]/25 p-4">
            <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#34D399]" aria-hidden="true" />
            <p className="font-sans text-xs text-[#A7F3D0]">{doneMessage}</p>
          </div>
          <Button
            type="button"
            variant="obsidian"
            size="lg"
            onClick={() => navigate("/auth/sign-in", { replace: true })}
            className="w-full"
          >
            Sign In with New Password
          </Button>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      eyebrow="Account Recovery"
      title="Choose a new password."
      subtitle="Set a new password. All earlier sessions will be signed out."
      footer={
        <p>
          Need a fresh token?{" "}
          <Link
            to="/auth/recover-account"
            className="font-medium text-[#9c9c9c] underline-offset-4 hover:underline"
          >
            Request account recovery
          </Link>
        </p>
      }
    >
      <form
        noValidate
        onSubmit={(e) => {
          void handleSubmit(onSubmit)(e);
        }}
        className="space-y-4"
      >
        {serverError ? (
          <div
            role="alert"
            className="rounded-lg border border-[#EF4444]/40 bg-[#991B1B]/25 px-4 py-3 font-sans text-xs text-[#FECACA]"
          >
            {serverError}
          </div>
        ) : null}

        {queryToken ? (
          <div className="rounded-lg border border-[#34D399]/35 bg-[#064E3B]/25 px-4 py-2.5 font-sans text-xs text-[#A7F3D0]">
            Recovery token loaded from your email link. Choose a new password below.
          </div>
        ) : null}

        <FormField
          label="Single-use recovery token"
          required
          tone="obsidian"
          error={errors.token?.message}
        >
          {(a11y) => (
            <input
              {...a11y}
              {...register("token")}
              type="text"
              spellCheck={false}
              placeholder="Paste recovery token"
              className={`${inputClassName("obsidian", Boolean(errors.token))} font-mono`}
            />
          )}
        </FormField>

        <PasswordField
          label="New password"
          required
          tone="obsidian"
          autoComplete="new-password"
          placeholder="Minimum 8 characters"
          error={errors.newPassword?.message}
          {...register("newPassword")}
        />

        <PasswordField
          label="Confirm new password"
          required
          tone="obsidian"
          autoComplete="new-password"
          placeholder="Re-enter new password"
          error={errors.confirmPassword?.message}
          {...register("confirmPassword")}
        />

        <Button type="submit" variant="obsidian" size="lg" loading={isSubmitting} className="w-full">
          Update Password
        </Button>
      </form>
    </AuthShell>
  );
}
