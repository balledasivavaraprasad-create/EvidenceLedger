import { useId, type ReactNode } from "react";

export interface FormFieldProps {
  id?: string;
  label: string;
  hint?: string;
  error?: string;
  required?: boolean;
  tone?: "light" | "obsidian";
  labelExtra?: ReactNode;
  children: (inputProps: {
    id: string;
    "aria-invalid"?: boolean;
    "aria-describedby"?: string;
  }) => ReactNode;
}

export function FormField({
  id: providedId,
  label,
  hint,
  error,
  required,
  tone = "light",
  labelExtra,
  children,
}: FormFieldProps) {
  const generatedId = useId();
  const id = providedId ?? generatedId;
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const describedBy = [errorId, hintId].filter(Boolean).join(" ") || undefined;

  const isObsidian = tone === "obsidian";

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between gap-2">
        <label
          htmlFor={id}
          className={`block font-sans text-xs font-medium tracking-wide ${
            isObsidian ? "text-[#E5E2DA]" : "text-[#131313]"
          }`}
        >
          {label}
          {required ? (
            <span className={isObsidian ? "ml-0.5 text-[#9c9c9c]" : "ml-0.5 text-[#606060]"}>*</span>
          ) : null}
        </label>
        {labelExtra}
      </div>

      {children({
        id,
        "aria-invalid": error ? true : undefined,
        "aria-describedby": describedBy,
      })}

      {error ? (
        <p
          id={errorId}
          role="alert"
          className={`font-sans text-xs ${isObsidian ? "text-[#FCA5A5]" : "text-[#B91C1C]"}`}
        >
          {error}
        </p>
      ) : null}

      {hint ? (
        <p
          id={hintId}
          className={`font-sans text-xs ${isObsidian ? "text-[#a5a5a5]" : "text-[#626262]"}`}
        >
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export function inputClassName(tone: "light" | "obsidian" = "light", hasError = false): string {
  if (tone === "obsidian") {
    return `w-full rounded-lg border px-3.5 py-2.5 font-sans text-sm text-[#F4F2ED] placeholder:text-[#888888] bg-[#0f0f0f]/85 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#9c9c9c] ${
      hasError ? "border-[#EF4444]" : "border-[#F4F2ED]/16 hover:border-[#F4F2ED]/28 focus:border-[#9c9c9c]"
    }`;
  }
  return `w-full rounded-lg border px-3.5 py-2.5 font-sans text-sm text-[#131313] placeholder:text-[#868686] bg-[#FFFFFF] transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#606060] ${
    hasError ? "border-[#B91C1C]" : "border-[#131313]/18 hover:border-[#131313]/32 focus:border-[#606060]"
  }`;
}
