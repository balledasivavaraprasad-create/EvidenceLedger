import { z } from "zod";

export const USERNAME_REGEX = /^[a-z0-9][a-z0-9_.-]{2,29}$/;

export function normalizeUsernameInput(raw: string): string {
  return raw.trim().replace(/^@+/, "").toLowerCase();
}

export function evaluatePasswordStrength(password: string): {
  score: 0 | 1 | 2 | 3 | 4;
  label: string;
  checks: {
    minLength: boolean;
    hasLower: boolean;
    hasUpper: boolean;
    hasDigit: boolean;
    hasSymbol: boolean;
  };
} {
  const checks = {
    minLength: password.length >= 8,
    hasLower: /[a-z]/.test(password),
    hasUpper: /[A-Z]/.test(password),
    hasDigit: /\d/.test(password),
    hasSymbol: /[^A-Za-z0-9]/.test(password),
  };

  let passed = 0;
  if (checks.minLength) passed += 1;
  if (checks.hasLower && checks.hasUpper) passed += 1;
  if (checks.hasDigit) passed += 1;
  if (checks.hasSymbol) passed += 1;

  const score = (password.length === 0 ? 0 : Math.min(4, passed)) as 0 | 1 | 2 | 3 | 4;
  const labels = ["Enter password", "Too short", "Fair", "Strong", "Very strong"];
  return { score, label: labels[score], checks };
}

export const signUpSchema = z
  .object({
    first_name: z.string().trim().min(1, "First name is required").max(60),
    last_name: z.string().trim().min(1, "Last name is required").max(60),
    email: z.string().trim().email("Enter a valid email address").max(320),
    username: z
      .string()
      .trim()
      .transform((v) => v.replace(/^@+/, "").toLowerCase())
      .refine((v) => USERNAME_REGEX.test(v), {
        message: "3-30 lowercase letters, numbers, dots, underscores, or hyphens (start alphanumeric)",
      }),
    password: z
      .string()
      .min(8, "Password must be at least 8 characters")
      .max(128, "Password must be under 128 characters"),
    confirmPassword: z.string().min(1, "Re-enter your password"),
  })
  .refine((data) => data.password === data.confirmPassword, {
    path: ["confirmPassword"],
    message: "Passwords do not match",
  });

export type SignUpFormValues = z.infer<typeof signUpSchema>;

export const signInSchema = z.object({
  identifier: z.string().trim().min(1, "Enter your email address or username").max(320),
  password: z.string().min(1, "Password is required").max(128),
  rememberIdentifier: z.boolean().optional(),
});

export type SignInFormValues = z.infer<typeof signInSchema>;

export const recoverAccountSchema = z.object({
  email: z.string().trim().email("Enter a valid email address").max(320),
});

export type RecoverAccountValues = z.infer<typeof recoverAccountSchema>;

export const resetPasswordSchema = z
  .object({
    email: recoverAccountSchema.shape.email,
    code: z.string().trim().regex(/^[0-9]{6}$/, "Enter the six-digit code from your email"),
    newPassword: z
      .string()
      .min(8, "Password must be at least 8 characters")
      .max(128, "Password must be under 128 characters"),
    confirmPassword: z.string().min(1, "Re-enter your new password"),
  })
  .refine((data) => data.newPassword === data.confirmPassword, {
    path: ["confirmPassword"],
    message: "Passwords do not match",
  });

export type ResetPasswordValues = z.infer<typeof resetPasswordSchema>;

export const onboardingUsernameSchema = z.object({
  username: z
    .string()
    .trim()
    .transform((v) => v.toLowerCase())
    .refine((v) => USERNAME_REGEX.test(v), {
      message: "3-30 lowercase letters, numbers, dots, underscores, or hyphens",
    }),
});

export type OnboardingUsernameValues = z.infer<typeof onboardingUsernameSchema>;
