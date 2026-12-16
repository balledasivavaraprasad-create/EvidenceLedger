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
            isObsidian ? "text-[#E5E2DA]" : "text-[#16130f]"
          }`}
        >
          {label}
          {required ? (
            <span className={isObsidian ? "ml-0.5 text-[#e28d63]" : "ml-0.5 text-[#ad4f20]"}>*</span>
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
          className={`font-sans text-xs ${isObsidian ? "text-[#b1a394]" : "text-[#6d6052]"}`}
        >
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export function inputClassName(tone: "light" | "obsidian" = "light", hasError = false): string {
  if (tone === "obsidian") {
    return `w-full rounded-lg border px-3.5 py-2.5 font-sans text-sm text-[#F4F2ED] placeholder:text-[#938677] bg-[#110f0c]/85 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#e28d63] ${
      hasError ? "border-[#EF4444]" : "border-[#F4F2ED]/16 hover:border-[#F4F2ED]/28 focus:border-[#e28d63]"
    }`;
  }
  return `w-full rounded-lg border px-3.5 py-2.5 font-sans text-sm text-[#16130f] placeholder:text-[#918476] bg-[#FFFFFF] transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#ad4f20] ${
    hasError ? "border-[#B91C1C]" : "border-[#16130f]/18 hover:border-[#16130f]/32 focus:border-[#ad4f20]"
  }`;
}
