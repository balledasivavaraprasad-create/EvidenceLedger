import { useId, useState } from "react";

export interface SegmentedOtpInputProps {
  value: string;
  onChange: (nextValue: string) => void;
  mode?: "totp" | "recovery";
  label?: string;
  error?: string;
  tone?: "light" | "obsidian";
  disabled?: boolean;
}

/**
 * Single semantic OTP input styled with visual 6-digit slots when in TOTP mode,
 * supporting password-manager autofill, full paste, keyboard navigation, and screen readers.
 */
export function SegmentedOtpInput({
  value,
  onChange,
  mode = "totp",
  label = "Authenticator code",
  error,
  tone = "obsidian",
  disabled = false,
}: SegmentedOtpInputProps) {
  const inputId = useId();
  const errorId = error ? `${inputId}-error` : undefined;
  const [focused, setFocused] = useState(false);
  const isObsidian = tone === "obsidian";

  const handleChange = (raw: string) => {
    if (mode === "totp") {
      const digits = raw.replace(/\D/g, "").slice(0, 6);
      onChange(digits);
    } else {
      const cleaned = raw.toUpperCase().replace(/[^A-Z0-9-]/g, "").slice(0, 24);
      onChange(cleaned);
    }
  };

  if (mode === "recovery") {
    return (
      <div className="space-y-1.5">
        <label
          htmlFor={inputId}
          className={`block font-sans text-xs font-medium tracking-wide ${
            isObsidian ? "text-[#E5E2DA]" : "text-[#16130f]"
          }`}
        >
          {label}
        </label>
        <input
          id={inputId}
          type="text"
          value={value}
          disabled={disabled}
          autoComplete="off"
          spellCheck={false}
          placeholder="XXXX-XXXX"
          aria-invalid={error ? true : undefined}
          aria-describedby={errorId}
          onChange={(e) => handleChange(e.target.value)}
          className={`w-full rounded-lg border px-3.5 py-2.5 font-mono text-sm tracking-[0.18em] uppercase transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 ${
            isObsidian
              ? "border-[#F4F2ED]/18 bg-[#110f0c]/90 text-[#F4F2ED] placeholder:text-[#7d6f60] focus-visible:outline-[#e28d63]"
              : "border-[#16130f]/20 bg-white text-[#16130f] placeholder:text-[#918476] focus-visible:outline-[#ad4f20]"
          }`}
        />
        {error ? (
          <p
            id={errorId}
            role="alert"
            className={`font-sans text-xs ${isObsidian ? "text-[#FCA5A5]" : "text-[#B91C1C]"}`}
          >
            {error}
          </p>
        ) : null}
      </div>
    );
  }

  const digits = value.padEnd(6, " ").slice(0, 6).split("");

  return (
    <div className="space-y-2">
      <label
        htmlFor={inputId}
        className={`block font-sans text-xs font-medium tracking-wide ${
          isObsidian ? "text-[#E5E2DA]" : "text-[#16130f]"
        }`}
      >
        {label}
      </label>

      <div className="relative">
        {/* Visual 6-cell overlay (purely presentational; interactive focus remains on single semantic input) */}
        <div className="grid grid-cols-6 gap-2" aria-hidden="true">
          {digits.map((digit, index) => {
            const isActiveCell = focused && index === Math.min(value.length, 5);
            const hasDigit = digit !== " ";
            return (
              <div
                key={index}
                className={`flex h-12 items-center justify-center rounded-lg border font-mono text-lg font-medium tabular-nums transition-all duration-150 ${
                  error
                    ? isObsidian
                      ? "border-[#EF4444] bg-[#110f0c]/90 text-[#F4F2ED]"
                      : "border-[#B91C1C] bg-white text-[#16130f]"
                    : isActiveCell
                      ? isObsidian
                        ? "border-[#e28d63] bg-[#1e1a15] text-[#F4F2ED] ring-2 ring-[#e28d63]/35"
                        : "border-[#ad4f20] bg-[#fcf4ef] text-[#16130f] ring-2 ring-[#ad4f20]/25"
                      : hasDigit
                        ? isObsidian
                          ? "border-[#F4F2ED]/30 bg-[#191512] text-[#F4F2ED]"
                          : "border-[#16130f]/30 bg-white text-[#16130f]"
                        : isObsidian
                          ? "border-[#F4F2ED]/14 bg-[#110f0c]/75 text-[#7d6f60]"
                          : "border-[#16130f]/16 bg-[#F9F7F1] text-[#9f9284]"
                }`}
              >
                {hasDigit ? digit : "·"}
              </div>
            );
          })}
        </div>

        {/* Genuine single accessible numeric OTP input */}
        <input
          id={inputId}
          type="text"
          inputMode="numeric"
          autoComplete="one-time-code"
          pattern="[0-9]*"
          maxLength={6}
          value={value}
          disabled={disabled}
          aria-invalid={error ? true : undefined}
          aria-describedby={errorId}
          aria-label={label}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          onChange={(e) => handleChange(e.target.value)}
          className="absolute inset-0 h-full w-full cursor-text opacity-0"
        />
      </div>

      {error ? (
        <p
          id={errorId}
          role="alert"
          className={`font-sans text-xs ${isObsidian ? "text-[#FCA5A5]" : "text-[#B91C1C]"}`}
        >
          {error}
        </p>
      ) : null}
    </div>
  );
}
