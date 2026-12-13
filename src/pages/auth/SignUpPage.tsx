import { zodResolver } from "@hookform/resolvers/zod";
import { CheckCircle2, Loader2, XCircle } from "lucide-react";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { GoogleSignInButton } from "@/components/auth/GoogleSignInButton";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { useAnnouncer } from "@/components/ui/LiveAnnouncer";
import { PasswordField } from "@/components/ui/PasswordField";
import { authApi } from "@/lib/api/auth";
import { ApiClientError } from "@/lib/api/client";
import { useUsernameAvailability } from "@/lib/auth/useUsernameAvailability";
import {
  evaluatePasswordStrength,
  normalizeUsernameInput,
  signUpSchema,
  type SignUpFormValues,
} from "@/lib/validation/authSchemas";

export function SignUpPage() {
  const navigate = useNavigate();
  const { announce } = useAnnouncer();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    control,
    setError,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<SignUpFormValues>({
    resolver: zodResolver(signUpSchema),
    mode: "onTouched",
    defaultValues: {
      first_name: "",
      last_name: "",
      email: "",
      username: "",
      password: "",
      confirmPassword: "",
    },
  });

  const watchedUsername = useWatch({ control, name: "username" }) ?? "";
  const watchedPassword = useWatch({ control, name: "password" }) ?? "";
  const usernameCheck = useUsernameAvailability(watchedUsername);
  const strength = evaluatePasswordStrength(watchedPassword);

  const onSubmit = async (values: SignUpFormValues) => {
    setServerError(null);
    if (usernameCheck.status === "unavailable") {
      setError("username", { message: usernameCheck.message });
      return;
    }

    try {
      const result = await authApi.register({
        first_name: values.first_name.trim(),
        last_name: values.last_name.trim(),
        email: values.email.trim(),
        username: normalizeUsernameInput(values.username),
        password: values.password,
      });

      reset({
        first_name: "",
        last_name: "",
        email: "",
        username: "",
        password: "",
        confirmPassword: "",
      });

      announce("Account created. Next step: verify your email address.", "polite");
      navigate("/auth/verify-email", {
        replace: true,
        state: {
          email: result.email,
          username: result.username,
          deliveryStatus: result.email_delivery_status,
          deliveryNote: result.email_delivery_note ?? result.message,
          debugToken: result.debug_verification_token ?? undefined,
        },
      });
    } catch (err) {
      if (err instanceof ApiClientError) {
        if (err.status === 409) {
          if (err.detail.toLowerCase().includes("username")) {
            setError("username", { message: err.detail });
          } else {
            setError("email", { message: err.detail });
          }
          setServerError(err.detail);
        } else {
          setServerError(err.detail);
        }
      } else {
        setServerError("Registration could not be completed. Please try again.");
      }
      announce("Registration error occurred", "assertive");
    }
  };

  const strengthBarColors = [
    "bg-white/10",
    "bg-[#EF4444]",
    "bg-[#F59E0B]",
    "bg-[#60A5FA]",
    "bg-[#10B981]",
  ];

  return (
    <AuthShell
      eyebrow="Researcher Onboarding · Step 01"
      title="Create your ledger account."
      subtitle="Register with a verified research identity, unique @handle, and TOTP multi-factor security before accessing paper workspaces."
      footer={
        <p>
          Already registered?{" "}
          <Link
            to="/auth/sign-in"
            className="font-medium text-[#60A5FA] underline-offset-4 hover:underline"
          >
            Sign in to your account
          </Link>
        </p>
      }
    >
      <div className="space-y-6">
        <GoogleSignInButton onError={(msg) => setServerError(msg)} />

        <div className="relative flex items-center" aria-hidden="true">
          <div className="w-full border-t border-white/12" />
          <span className="shrink-0 bg-transparent px-3 font-mono text-[11px] uppercase tracking-[0.12em] text-[#8E9AAE]">
            Or register with email
          </span>
          <div className="w-full border-t border-white/12" />
        </div>

        {serverError ? (
          <div
            role="alert"
            className="rounded-lg border border-[#EF4444]/40 bg-[#991B1B]/25 px-4 py-3 font-sans text-xs text-[#FECACA]"
          >
            {serverError}
          </div>
        ) : null}

        <form
          noValidate
          onSubmit={(e) => {
            void handleSubmit(onSubmit)(e);
          }}
          className="space-y-4"
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <FormField
              label="First name"
              required
              tone="obsidian"
              error={errors.first_name?.message}
            >
              {(a11y) => (
                <input
                  {...a11y}
                  {...register("first_name")}
                  type="text"
                  autoComplete="given-name"
                  placeholder="Ada"
                  className={inputClassName("obsidian", Boolean(errors.first_name))}
                />
              )}
            </FormField>

            <FormField
              label="Last name"
              required
              tone="obsidian"
              error={errors.last_name?.message}
            >
              {(a11y) => (
                <input
                  {...a11y}
                  {...register("last_name")}
                  type="text"
                  autoComplete="family-name"
                  placeholder="Lovelace"
                  className={inputClassName("obsidian", Boolean(errors.last_name))}
                />
              )}
            </FormField>
          </div>

          <FormField
            label="Email address"
            required
            tone="obsidian"
            error={errors.email?.message}
            hint="Used for verification, recovery notices, and security alerts."
          >
            {(a11y) => (
              <input
                {...a11y}
                {...register("email")}
                type="email"
                autoComplete="email"
                spellCheck={false}
                placeholder="ada@lab.org"
                className={inputClassName("obsidian", Boolean(errors.email))}
              />
            )}
          </FormField>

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
                <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[#9BA6B6]">
                  <Loader2 className="h-3 w-3 animate-spin" aria-hidden="true" />
                  Checking…
                </span>
              ) : usernameCheck.status === "available" ? (
                <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[#34D399]">
                  <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                  {usernameCheck.message}
                </span>
              ) : usernameCheck.status === "unavailable" || usernameCheck.status === "invalid" ? (
                <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[#FCA5A5]">
                  <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                  {usernameCheck.status === "invalid" ? "Invalid format" : "Unavailable"}
                </span>
              ) : null
            }
            hint="Normalized to lowercase. 3-30 characters using letters, numbers, '.', '_', or '-'."
          >
            {(a11y) => (
              <div className="relative">
                <span
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-y-0 left-3.5 flex items-center font-mono text-sm text-[#7E8999]"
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
                  placeholder="ada_lovelace"
                  className={`${inputClassName(
                    "obsidian",
                    Boolean(errors.username || usernameCheck.status === "unavailable"),
                  )} pl-8 font-mono`}
                />
              </div>
            )}
          </FormField>

          <div className="space-y-2">
            <PasswordField
              label="Password"
              required
              tone="obsidian"
              autoComplete="new-password"
              placeholder="Minimum 8 characters"
              error={errors.password?.message}
              {...register("password")}
            />

            {/* Accessible Password Strength Meter */}
            <div className="space-y-1.5" aria-live="polite">
              <div className="grid grid-cols-4 gap-1.5" aria-hidden="true">
                {[1, 2, 3, 4].map((segment) => (
                  <div
                    key={segment}
                    className={`h-1 rounded-full transition-colors duration-200 ${
                      strength.score >= segment ? strengthBarColors[strength.score] : "bg-white/10"
                    }`}
                  />
                ))}
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] text-[#9BA6B6]">
                <span>Strength: {strength.label}</span>
                <span>
                  {strength.checks.minLength ? "8+ chars ✓" : "8+ chars"} ·{" "}
                  {strength.checks.hasUpper && strength.checks.hasLower ? "Aa ✓" : "Upper+lower"} ·{" "}
                  {strength.checks.hasDigit ? "0-9 ✓" : "Digit"}
                </span>
              </div>
            </div>
          </div>

          <PasswordField
            label="Re-enter password"
            required
            tone="obsidian"
            autoComplete="new-password"
            placeholder="Confirm password"
            error={errors.confirmPassword?.message}
            {...register("confirmPassword")}
          />

          <div className="pt-2">
            <Button
              type="submit"
              variant="obsidian"
              size="lg"
              loading={isSubmitting}
              className="w-full"
            >
              Create Account &amp; Continue
            </Button>
          </div>
        </form>
      </div>
    </AuthShell>
  );
}
