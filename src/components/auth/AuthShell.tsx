import { BrandMark } from "@/components/ui/BrandMark";
import { ArrowLeft } from "@/components/icons";
import { useEffect, useRef, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { usePageEntrance } from "@/motion/workspaceMotion";

export interface AuthShellProps {
  eyebrow: string;
  title: string;
  subtitle: string;
  children: ReactNode;
  footer?: ReactNode;
}

export function AuthShell({ eyebrow, title, subtitle, children, footer }: AuthShellProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  usePageEntrance(containerRef, title);
  useEffect(() => { const previous = document.title; document.title = title + " — EvidenceLedger"; return () => { document.title = previous; }; }, [title]);

  return (
    <div
      ref={containerRef}
      className="folio-auth el-obsidian-grid relative min-h-dvh text-[#F4F2ED] selection:bg-[#606060] selection:text-white"
    >
      <a href="#auth-main" className="skip-link visually-hidden">
        Skip to authentication form
      </a>

      {/* Top navigation strip */}
      <header className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-3 px-5 py-5 sm:px-8">
        <Link
          to="/"
          className="group inline-flex items-center gap-2.5 font-sans text-sm font-semibold tracking-[-0.02em] text-[#F4F2ED] transition-colors hover:text-[#9c9c9c] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#9c9c9c]"
        >
          <BrandMark size={32} />
          <span>EvidenceLedger</span>
        </Link>

        <Link
          to="/"
          className="inline-flex items-center gap-1.5 rounded-full border border-[#F4F2ED]/14 bg-[#111111]/80 px-3.5 py-1.5 font-sans text-xs font-medium text-[#cfcfcf] transition-colors hover:border-[#9c9c9c]/45 hover:text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#9c9c9c]"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Back to EvidenceLedger</span>
        </Link>
      </header>

      <main
        id="auth-main"
        className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-8 px-5 pb-14 pt-4 sm:px-8 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] lg:items-start lg:gap-12 lg:pt-8"
      >
        {/* Left: Editorial Archive & Filament Trace */}
        <aside className="space-y-7 min-w-0 lg:pt-6">
          <div data-motion="rise" className="space-y-3">
            <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#9c9c9c] uppercase">
              {eyebrow}
            </p>
            <h1 className="font-serif text-4xl font-normal leading-[1.12] tracking-[-0.03em] text-[#F4F2ED] sm:text-5xl">
              {title}
            </h1>
            <p className="max-w-md font-sans text-sm leading-relaxed text-[#b0b0b0]">{subtitle}</p>
          </div>

        </aside>

        {/* Right: Liquid Glass Authentication Stage */}
        <section
          data-motion="rise"
          aria-label={title}
          className="min-w-0"
        >
          <div className="liquid-glass-deep-obsidian rounded-2xl p-6 sm:p-8">
            {children}
            {footer ? (
              <div className="mt-6 border-t border-white/10 pt-5 text-center font-sans text-xs text-[#a5a5a5]">
                {footer}
              </div>
            ) : null}
          </div>
        </section>
      </main>
    </div>
  );
}
