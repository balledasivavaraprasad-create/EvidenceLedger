import { ArrowLeft, ShieldCheck } from "lucide-react";
import { useRef, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useFilamentTrace, usePageEntrance } from "@/motion/workspaceMotion";

export interface AuthShellProps {
  eyebrow: string;
  title: string;
  subtitle: string;
  children: ReactNode;
  footer?: ReactNode;
}

const ARCHIVE_SPINE_NODES = [
  { id: "claim", label: "Research Claim", meta: "Verbatim quote & span" },
  { id: "measurement", label: "Measurement", meta: "Normalized metric & unit" },
  { id: "conditions", label: "Conditions", meta: "SKU, precision, ISL/OSL" },
  { id: "evidence", label: "Source Evidence", meta: "Page, bbox, table cell" },
];

export function AuthShell({ eyebrow, title, subtitle, children, footer }: AuthShellProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const filamentRef = useRef<SVGSVGElement>(null);

  usePageEntrance(containerRef, title);
  useFilamentTrace(filamentRef, eyebrow);

  return (
    <div
      ref={containerRef}
      className="el-obsidian-grid relative min-h-dvh text-[#F4F2ED] selection:bg-[#2563EB] selection:text-white"
    >
      <a href="#auth-main" className="skip-link visually-hidden">
        Skip to authentication form
      </a>

      {/* Top navigation strip */}
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-5 py-5 sm:px-8">
        <Link
          to="/"
          className="group inline-flex items-center gap-2.5 font-sans text-sm font-semibold tracking-[-0.02em] text-[#F4F2ED] transition-colors hover:text-[#60A5FA] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#60A5FA]"
        >
          <span
            aria-hidden="true"
            className="flex h-7 w-7 items-center justify-center rounded-md border border-[#F4F2ED]/20 bg-[#141A26] font-mono text-[11px] font-semibold text-[#60A5FA]"
          >
            EL
          </span>
          <span>EvidenceLedger</span>
        </Link>

        <Link
          to="/"
          className="inline-flex items-center gap-1.5 rounded-full border border-[#F4F2ED]/14 bg-[#0D1119]/80 px-3.5 py-1.5 font-sans text-xs font-medium text-[#C8D0DC] transition-colors hover:border-[#60A5FA]/45 hover:text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#60A5FA]"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Return to Archive</span>
        </Link>
      </header>

      <main
        id="auth-main"
        className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-8 px-5 pb-14 pt-4 sm:px-8 lg:grid-cols-12 lg:items-start lg:gap-12 lg:pt-8"
      >
        {/* Left: Editorial Archive & Filament Trace */}
        <aside className="space-y-7 lg:col-span-5 lg:pt-6">
          <div data-motion="rise" className="space-y-3">
            <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#60A5FA] uppercase">
              {eyebrow}
            </p>
            <h1 className="font-sans text-3xl font-semibold leading-[1.12] tracking-[-0.03em] text-[#F4F2ED] sm:text-4xl">
              {title}
            </h1>
            <p className="max-w-md font-sans text-sm leading-relaxed text-[#A7B1C2]">{subtitle}</p>
          </div>

          {/* Cobalt Filament Proof Chain (hidden on compact mobile to keep form immediately above the fold) */}
          <div
            data-motion="rise"
            className="hidden rounded-2xl border border-[#F4F2ED]/10 bg-[#0B0F18]/75 p-5 backdrop-blur-md lg:block"
          >
            <div className="mb-4 flex items-center justify-between">
              <span className="font-mono text-[11px] tracking-[0.1em] text-[#8FA1B9] uppercase">
                Traceability Spine
              </span>
              <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-[#34D399]">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                Zero client tokens
              </span>
            </div>

            <div className="relative pl-6">
              <svg
                ref={filamentRef}
                className="pointer-events-none absolute left-1.5 top-2 h-[calc(100%-1rem)] w-4"
                viewBox="0 0 16 180"
                fill="none"
                aria-hidden="true"
              >
                <path
                  data-filament-path="true"
                  d="M8 4 V176"
                  stroke="#2563EB"
                  strokeWidth="1.75"
                  strokeLinecap="round"
                />
                <circle cx="8" cy="8" r="3" fill="#60A5FA" />
                <circle cx="8" cy="64" r="2.5" fill="#2563EB" />
                <circle cx="8" cy="120" r="2.5" fill="#2563EB" />
                <circle cx="8" cy="172" r="3" fill="#1B7F5C" />
              </svg>

              <ol className="space-y-4">
                {ARCHIVE_SPINE_NODES.map((node, idx) => (
                  <li key={node.id} className="flex items-baseline justify-between gap-3">
                    <div>
                      <p className="font-sans text-xs font-medium text-[#ECEAE4]">
                        0{idx + 1}. {node.label}
                      </p>
                      <p className="font-mono text-[11px] text-[#8A96A8]">{node.meta}</p>
                    </div>
                  </li>
                ))}
              </ol>
            </div>
          </div>
        </aside>

        {/* Right: Liquid Glass Authentication Stage */}
        <section
          data-motion="rise"
          aria-label={title}
          className="lg:col-span-7"
        >
          <div className="liquid-glass-deep-obsidian rounded-2xl p-6 sm:p-8">
            {children}
            {footer ? (
              <div className="mt-6 border-t border-white/10 pt-5 text-center font-sans text-xs text-[#9BA6B6]">
                {footer}
              </div>
            ) : null}
          </div>
        </section>
      </main>
    </div>
  );
}
