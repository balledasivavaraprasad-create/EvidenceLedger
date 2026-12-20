import { Loader2 } from "@/components/icons";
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
    "bg-[#131313] text-[#F4F2ED] hover:bg-[#272727] border border-transparent shadow-xs focus-visible:outline-[#606060]",
  cobalt:
    "bg-[#606060] text-white hover:bg-[#4d4d4d] border border-transparent shadow-xs focus-visible:outline-[#9c9c9c]",
  secondary:
    "bg-[#F9F7F1] text-[#131313] hover:bg-[#EFECE4] border border-[#131313]/18 focus-visible:outline-[#606060]",
  ghost:
    "bg-transparent text-[#464646] hover:bg-[#131313]/6 hover:text-[#131313] border border-transparent focus-visible:outline-[#606060]",
  danger:
    "bg-[#991B1B] text-white hover:bg-[#7F1D1D] border border-transparent focus-visible:outline-[#EF4444]",
  obsidian:
    "bg-[#F4F2ED] text-[#0b0b0b] hover:bg-[#9c9c9c] hover:text-[#0b0b0b] border border-transparent focus-visible:outline-[#9c9c9c]",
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
      disabled={isDisabled}
      aria-busy={loading || undefined}
      data-variant={variant}
      data-control
      data-state={loading ? "loading" : "idle"}
      className={`inline-flex items-center justify-center font-sans font-medium tracking-[-0.01em] transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-55 ${VARIANT_CLASSES[variant]} ${SIZE_CLASSES[size]} ${className}`}
      {...props}
    >
      {loading ? (
        <Loader2 key="loading" className="h-4 w-4 shrink-0 animate-spin" aria-hidden="true" />
      ) : (
        leftIcon && (
          <span key="idle" className="control-icon inline-flex shrink-0" aria-hidden="true">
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
