import { zodResolver } from "@hookform/resolvers/zod";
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
  const [error, setError] = useState<string | null>(null);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<RecoverAccountValues>({
    resolver: zodResolver(recoverAccountSchema),
    defaultValues: { email: "" },
  });

  const submit = async ({ email }: RecoverAccountValues) => {
    setError(null);
    try {
      await authApi.recoverAccount(email.trim());
      navigate("/auth/reset-password", { state: { email: email.trim() } });
    } catch (err) {
      setError(err instanceof ApiClientError ? err.detail : "Could not request a code. Please try again.");
    }
  };

  return (
    <AuthShell eyebrow="Account recovery" title="Forgot your password?"
      subtitle="Enter your account email to request a six-digit reset code."
      footer={<Link className="font-medium underline underline-offset-4" to="/auth/sign-in">Back to sign in</Link>}>
      <form noValidate onSubmit={handleSubmit(submit)} className="space-y-5">
        {error && <p role="alert" className="rounded-lg border px-4 py-3 text-sm">{error}</p>}
        <FormField label="Email address" required tone="obsidian" error={errors.email?.message}>
          {(a11y) => <input {...a11y} {...register("email")} type="email" autoComplete="email"
            className={inputClassName("obsidian", Boolean(errors.email))} />}
        </FormField>
        <Button type="submit" variant="obsidian" size="lg" className="w-full" loading={isSubmitting}>
          Send reset code
        </Button>
        <Link className="block text-center text-sm font-medium underline underline-offset-4" to="/auth/reset-password">
          I already have a code
        </Link>
      </form>
    </AuthShell>
  );
}
