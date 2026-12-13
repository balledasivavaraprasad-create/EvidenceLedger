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
            isObsidian ? "text-[#E5E2DA]" : "text-[#0E141B]"
          }`}
        >
          {label}
          {required ? (
            <span className={isObsidian ? "ml-0.5 text-[#60A5FA]" : "ml-0.5 text-[#2563EB]"}>*</span>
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
          className={`font-sans text-xs ${isObsidian ? "text-[#9BA6B6]" : "text-[#586375]"}`}
        >
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export function inputClassName(tone: "light" | "obsidian" = "light", hasError = false): string {
  if (tone === "obsidian") {
    return `w-full rounded-lg border px-3.5 py-2.5 font-sans text-sm text-[#F4F2ED] placeholder:text-[#7E8999] bg-[#0B0F18]/85 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#60A5FA] ${
      hasError ? "border-[#EF4444]" : "border-[#F4F2ED]/16 hover:border-[#F4F2ED]/28 focus:border-[#60A5FA]"
    }`;
  }
  return `w-full rounded-lg border px-3.5 py-2.5 font-sans text-sm text-[#0E141B] placeholder:text-[#7D8796] bg-[#FFFFFF] transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#2563EB] ${
    hasError ? "border-[#B91C1C]" : "border-[#0E141B]/18 hover:border-[#0E141B]/32 focus:border-[#2563EB]"
  }`;
}
