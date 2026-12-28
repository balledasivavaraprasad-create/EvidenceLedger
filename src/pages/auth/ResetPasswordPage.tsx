import { zodResolver } from "@hookform/resolvers/zod";
import { CheckCircle2 } from "@/components/icons";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { PasswordField } from "@/components/ui/PasswordField";
import { authApi } from "@/lib/api/auth";
import { ApiClientError } from "@/lib/api/client";
import { resetPasswordSchema, type ResetPasswordValues } from "@/lib/validation/authSchemas";

export function ResetPasswordPage() {
  const location = useLocation();
  const navigate = useNavigate();

  const email = (location.state as { email?: string } | null)?.email ?? "";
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
      email, code: "",
      newPassword: "",
      confirmPassword: "",
    },
  });

  const onSubmit = async (values: ResetPasswordValues) => {
    setServerError(null);
    try {
      const res = await authApi.resetPassword(values.email, values.code, values.newPassword);
      reset({ email: "", code: "", newPassword: "", confirmPassword: "" });
      setDoneMessage(res.message);
    } catch (err) {
      setServerError(
        err instanceof ApiClientError ? err.detail : "This code is invalid or expired.",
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
          <div className="flex items-start gap-3 rounded-xl border border-[#10B981]/30 bg-[#eef4e6] p-4">
            <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#34502a]" aria-hidden="true" />
            <p className="font-sans text-xs text-[#233719]">{doneMessage}</p>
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
      subtitle="If an account matches this address, check your inbox for a six-digit code. It expires in 10 minutes."
      footer={
        <p>
          Didn’t receive a code?{" "}
          <Link
            to="/auth/recover-account"
            className="font-medium text-[#344829] underline-offset-4 hover:underline"
          >
            Request another code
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
            className="rounded-lg border border-[#EF4444]/40 bg-[#fff1ed] px-4 py-3 font-sans text-xs text-[#791d19]"
          >
            {serverError}
          </div>
        ) : null}

        <FormField label="Email address" required tone="obsidian" error={errors.email?.message}>
          {(a11y) => <input {...a11y} {...register("email")} type="email" autoComplete="email"
            className={inputClassName("obsidian", Boolean(errors.email))} />}
        </FormField>

        <FormField
          label="Six-digit code"
          required
          tone="obsidian"
          error={errors.code?.message}
        >
          {(a11y) => (
            <input
              {...a11y}
              {...register("code")}
              type="text"
              spellCheck={false}
              inputMode="numeric" autoComplete="one-time-code" maxLength={6} placeholder="6 digits"
              className={`${inputClassName("obsidian", Boolean(errors.code))} font-mono`}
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
