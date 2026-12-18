import { Eye, EyeOff } from "@/components/icons";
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
                  ? "text-[#b0b0b0] hover:bg-white/10 hover:text-white focus-visible:outline-[#9c9c9c]"
                  : "text-[#565656] hover:bg-[#131313]/6 hover:text-[#131313] focus-visible:outline-[#606060]"
              }`}
            >
              <span key={visible ? "visible" : "hidden"} className="control-icon">
              {visible ? (
                <EyeOff className="h-4 w-4" aria-hidden="true" />
              ) : (
                <Eye className="h-4 w-4" aria-hidden="true" />
              )}
              </span>
            </button>
          </div>
        )}
      </FormField>
    );
  },
);
