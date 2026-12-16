import { Loader2 } from "lucide-react";
import type { ButtonHTMLAttributes, ReactNode } from "react";

export type ButtonVariant = "primary" | "cobalt" | "secondary" | "ghost" | "danger" | "obsidian";
export type ButtonSize = "sm" | "md" | "lg";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "bg-[#16130f] text-[#F4F2ED] hover:bg-[#2c261f] border border-transparent shadow-xs focus-visible:outline-[#ad4f20]",
  cobalt:
    "bg-[#ad4f20] text-white hover:bg-[#8c401a] border border-transparent shadow-xs focus-visible:outline-[#e28d63]",
  secondary:
    "bg-[#F9F7F1] text-[#16130f] hover:bg-[#EFECE4] border border-[#16130f]/18 focus-visible:outline-[#ad4f20]",
  ghost:
    "bg-transparent text-[#4f4538] hover:bg-[#16130f]/6 hover:text-[#16130f] border border-transparent focus-visible:outline-[#ad4f20]",
  danger:
    "bg-[#991B1B] text-white hover:bg-[#7F1D1D] border border-transparent focus-visible:outline-[#EF4444]",
  obsidian:
    "bg-[#F4F2ED] text-[#0c0b09] hover:bg-[#e28d63] hover:text-[#0c0b09] border border-transparent focus-visible:outline-[#e28d63]",
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: "min-h-[34px] px-3 text-xs gap-1.5 rounded-md",
  md: "min-h-[42px] px-4 text-sm gap-2 rounded-lg",
  lg: "min-h-[46px] px-5 text-sm gap-2 rounded-lg",
};

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  disabled,
  leftIcon,
  rightIcon,
  className = "",
  type = "button",
  children,
  ...props
}: ButtonProps) {
  const isDisabled = disabled || loading;

  return (
    <button
      type={type}
      data-variant={variant}
      disabled={isDisabled}
      aria-busy={loading || undefined}
      className={`inline-flex items-center justify-center font-sans font-medium tracking-[-0.01em] transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-55 ${VARIANT_CLASSES[variant]} ${SIZE_CLASSES[size]} ${className}`}
      {...props}
    >
      {loading ? (
        <Loader2 className="h-4 w-4 shrink-0 animate-spin" aria-hidden="true" />
      ) : (
        leftIcon && (
          <span className="inline-flex shrink-0" aria-hidden="true">
            {leftIcon}
          </span>
        )
      )}
      <span>{children}</span>
      {!loading && rightIcon && (
        <span className="inline-flex shrink-0" aria-hidden="true">
          {rightIcon}
        </span>
      )}
    </button>
  );
}
