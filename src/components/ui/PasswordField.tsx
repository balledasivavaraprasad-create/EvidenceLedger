import { Eye, EyeOff } from "lucide-react";
import { forwardRef, useState, type InputHTMLAttributes } from "react";
import { FormField, inputClassName } from "./FormField";

export interface PasswordFieldProps
  extends Omit<InputHTMLAttributes<HTMLInputElement>, "type" | "id"> {
  id?: string;
  label: string;
  hint?: string;
  error?: string;
  required?: boolean;
  tone?: "light" | "obsidian";
}

export const PasswordField = forwardRef<HTMLInputElement, PasswordFieldProps>(
  function PasswordField(
    { id, label, hint, error, required, tone = "light", className = "", ...props },
    ref,
  ) {
    const [visible, setVisible] = useState(false);
    const isObsidian = tone === "obsidian";

    return (
      <FormField
        id={id}
        label={label}
        hint={hint}
        error={error}
        required={required}
        tone={tone}
      >
        {(a11yProps) => (
          <div className="relative">
            <input
              ref={ref}
              type={visible ? "text" : "password"}
              className={`${inputClassName(tone, Boolean(error))} pr-11 ${className}`}
              {...a11yProps}
              {...props}
            />
            <button
              type="button"
              onClick={() => setVisible((prev) => !prev)}
              aria-pressed={visible}
              aria-label={visible ? `Hide ${label.toLowerCase()}` : `Show ${label.toLowerCase()}`}
              className={`absolute inset-y-1 right-1 flex w-9 items-center justify-center rounded-md transition-colors focus-visible:outline-2 focus-visible:outline-offset-1 ${
                isObsidian
                  ? "text-[#A7B1C2] hover:bg-white/10 hover:text-white focus-visible:outline-[#60A5FA]"
                  : "text-[#4D5768] hover:bg-[#0E141B]/6 hover:text-[#0E141B] focus-visible:outline-[#2563EB]"
              }`}
            >
              {visible ? (
                <EyeOff className="h-4 w-4" aria-hidden="true" />
              ) : (
                <Eye className="h-4 w-4" aria-hidden="true" />
              )}
            </button>
          </div>
        )}
      </FormField>
    );
  },
);
