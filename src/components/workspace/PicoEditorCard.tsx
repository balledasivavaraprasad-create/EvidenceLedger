import { ClaimEvidence } from "@/components/icons";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { StatusBadge, toneForPicoSource } from "@/components/ui/StatusBadge";
import type { PicoBreakdown, PicoField } from "@/lib/api/contracts";
import { workspacesApi } from "@/lib/api/workspaces";

export const EMPTY_PICO: PicoBreakdown = {
  population: { value: "", source: "uncertain" },
  intervention: { value: "", source: "uncertain" },
  comparison: { value: "", source: "uncertain" },
  outcome: { value: "", source: "uncertain" },
};

const PICO_ROWS: Array<{
  key: keyof PicoBreakdown;
  code: string;
  label: string;
  placeholder: string;
}> = [
  {
    key: "population",
    code: "P",
    label: "Model / Workload Scope",
    placeholder: "e.g., Llama-3 8B / 70B on H100 SXM",
  },
  {
    key: "intervention",
    code: "I",
    label: "Optimization Technique",
    placeholder: "e.g., Speculative Decoding, FP8 KV Cache",
  },
  {
    key: "comparison",
    code: "C",
    label: "Baseline Condition",
    placeholder: "e.g., Standard BF16 autoregressive decoding",
  },
  {
    key: "outcome",
    code: "O",
    label: "Measured Outcome",
    placeholder: "e.g., TPOT p50 (ms/tok), throughput/GPU",
  },
];

export interface PicoEditorCardProps {
  question: string;
  pico: PicoBreakdown;
  onChange: (next: PicoBreakdown) => void;
  disabled?: boolean;
}

export function PicoEditorCard({ question, pico, onChange, disabled = false }: PicoEditorCardProps) {
  const [parsing, setParsing] = useState(false);
  const [parseError, setParseError] = useState<string | null>(null);

  const handleFieldChange = (key: keyof PicoBreakdown, nextVal: string) => {
    const updated: PicoField = {
      value: nextVal,
      source: nextVal.trim() ? "user" : "uncertain",
    };
    onChange({ ...pico, [key]: updated });
  };

  const handleAutoParse = async () => {
    if (question.trim().length < 5) {
      setParseError("Enter at least 5 characters in the research question to parse structure.");
      return;
    }
    setParseError(null);
    setParsing(true);
    try {
      const parsed = await workspacesApi.parsePico(question.trim());
      onChange(parsed);
    } catch {
      setParseError("Could not automatically parse question structure. You can edit fields directly.");
    } finally {
      setParsing(false);
    }
  };

  return (
    <section
      aria-label="Structured query decomposition"
      className="rounded-xl border border-[#131313]/12 bg-white/92 p-5 shadow-2xs"
    >
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="font-mono text-[11px] font-medium tracking-[0.1em] text-[#606060] uppercase">
            PICO Structural Decomposition
          </p>
          <p className="font-sans text-xs text-[#565656]">
            Inspect extracted query structure before executing. Manual edits preserve{" "}
            <span className="font-mono text-[#4d4d4d]">user</span> provenance.
          </p>
        </div>

        <Button
          type="button"
          variant="secondary"
          size="sm"
          disabled={disabled}
          loading={parsing}
          leftIcon={<ClaimEvidence className="h-3.5 w-3.5 text-[#606060]" />}
          onClick={() => {
            void handleAutoParse();
          }}
        >
          Analyze Structure
        </Button>
      </div>

      {parseError ? (
        <p role="alert" className="mb-3 font-sans text-xs text-[#B91C1C]">
          {parseError}
        </p>
      ) : null}

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {PICO_ROWS.map((row) => {
          const field = pico[row.key];
          return (
            <div
              key={row.key}
              className="space-y-1.5 rounded-lg border border-[#131313]/10 bg-[#FAF9F5] p-3"
            >
              <div className="flex items-center justify-between gap-2">
                <label
                  htmlFor={`pico-${row.key}`}
                  className="font-sans text-xs font-semibold text-[#131313]"
                >
                  <span className="mr-1.5 inline-flex h-5 w-5 items-center justify-center rounded bg-[#131313] font-mono text-[10px] text-[#F4F2ED]">
                    {row.code}
                  </span>
                  {row.label}
                </label>
                <StatusBadge tone={toneForPicoSource(field.source)}>
                  {field.source.replace("_", " ")}
                </StatusBadge>
              </div>
              <input
                id={`pico-${row.key}`}
                type="text"
                disabled={disabled}
                value={field.value}
                onChange={(e) => handleFieldChange(row.key, e.target.value)}
                placeholder={row.placeholder}
                className="w-full rounded-md border border-[#131313]/14 bg-white px-2.5 py-1.5 font-sans text-xs text-[#131313] placeholder:text-[#939393] focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[#606060]"
              />
            </div>
          );
        })}
      </div>
    </section>
  );
}
