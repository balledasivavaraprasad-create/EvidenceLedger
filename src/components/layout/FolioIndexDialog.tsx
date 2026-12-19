import { useEffect, useRef } from "react";
import { ArrowUpRight, X } from "@/components/icons";
import { Link } from "react-router-dom";
import { FOLIO_CHAPTERS, type FolioChapter } from "@/data/chapters";
import { useOptionalAuth } from "@/lib/auth/AuthContext";
import { gsap, useGSAP } from "@/motion/register";

interface FolioIndexDialogProps {
  open: boolean;
  activeChapterId: string;
  onClose: () => void;
  onSelectChapter: (chapter: FolioChapter) => void;
}

export function FolioIndexDialog({
  open,
  activeChapterId,
  onClose,
  onSelectChapter,
}: FolioIndexDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const itemsWrapRef = useRef<HTMLDivElement>(null);
  const headerBarRef = useRef<HTMLDivElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const triggerRef = useRef<HTMLElement | null>(null);
  const navigatingRef = useRef(false);
  const auth = useOptionalAuth();
  const isAuthenticated = auth?.status === "authenticated";

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (open && !dialog.open) {
      triggerRef.current = document.activeElement as HTMLElement;
      navigatingRef.current = false;
      dialog.showModal();
      closeRef.current?.focus({ preventScroll: true });
      dialog.scrollTop = 0;
      itemsWrapRef.current?.parentElement?.scrollTo(0, 0);
    } else if (!open && dialog.open) {
      dialog.close();
      if (!navigatingRef.current) triggerRef.current?.focus({ preventScroll: true });
    }
  }, [open]);

  useGSAP(
    () => {
      if (!open || !itemsWrapRef.current || !headerBarRef.current) return;

      const mm = gsap.matchMedia();
      mm.add("(prefers-reduced-motion: no-preference)", () => {
        const rows = itemsWrapRef.current?.querySelectorAll("[data-menu-row]") ?? [];
        if (rows.length > 0) {
          gsap.fromTo(
            rows,
            { autoAlpha: 0, y: 24 },
            {
              autoAlpha: 1,
              y: 0,
              duration: 0.45,
              stagger: 0.045,
              ease: "power3.out",
              clearProps: "transform",
            },
          );
        }
      });
    },
    { dependencies: [open] },
  );

  return (
    <dialog
      ref={dialogRef}
      aria-label="EvidenceLedger chapter index"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClick={(event) => {
        if (event.target === dialogRef.current) {
          onClose();
        }
      }}
      className="menu-takeover z-[var(--z-overlay)] overflow-hidden text-[#F4F2ED]"
    >
      <div className="folio-container flex h-dvh min-h-0 flex-col py-6 sm:py-8">
        <div
          ref={headerBarRef}
          className="shrink-0 flex items-center justify-between border-b border-white/12 pb-5"
        >
          <div className="flex items-center gap-3">
            <span className="inline-block h-2 w-2 rounded-full bg-[#7b7b7b]" aria-hidden="true" />
            <span className="font-serif text-xl tracking-tight text-[#F4F2ED]">
              EvidenceLedger
            </span>
            <span className="hidden font-mono text-xs tracking-[0.14em] text-[#a4a4a4] uppercase sm:inline">
              / Chapters 01–{FOLIO_CHAPTERS.at(-1)?.number}
            </span>
          </div>

          <button
            ref={closeRef}
            autoFocus
            type="button"
            onClick={onClose}
            aria-label="Close chapter menu"
            className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-white/18 bg-white/5 px-4 font-mono text-xs tracking-[0.12em] text-[#F4F2ED] uppercase transition-colors hover:border-[#9c9c9c] hover:bg-white/10"
          >
            <span>Close</span>
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <nav aria-label="Chapter index" className="min-h-0 flex-1 overflow-y-auto overscroll-contain py-5">
          <div ref={itemsWrapRef} className="grid grid-cols-1 gap-2 lg:grid-cols-2 lg:gap-x-12">
            {FOLIO_CHAPTERS.map((chapter) => {
              const isCurrent = chapter.id === activeChapterId;
              return (
                <a
                  key={chapter.id}
                  href={chapter.href}
                  data-menu-row
                  onClick={(event) => {
                    event.preventDefault();
                    navigatingRef.current = true;
                    dialogRef.current?.close();
                    onSelectChapter(chapter);
                  }}
                  aria-current={isCurrent ? "location" : undefined}
                  className="group relative flex min-h-[84px] items-center justify-between gap-4 border-b border-white/10 py-4 transition-colors hover:border-[#7b7b7b]/65"
                >
                  <div className="flex items-baseline gap-5 sm:gap-7">
                    <span
                      className={`font-serif text-4xl leading-none font-normal transition-all duration-300 sm:text-5xl ${
                        isCurrent
                          ? "text-[#9c9c9c]"
                          : "stroke-display-light group-hover:text-[#F4F2ED]"
                      }`}
                    >
                      {chapter.number}
                    </span>

                    <div className="space-y-1">
                      <div className="flex items-center gap-2.5">
                        <span className="font-serif text-xl text-[#F4F2ED] transition-transform duration-300 group-hover:translate-x-1 sm:text-2xl">
                          {chapter.title}
                        </span>
                        {isCurrent && (
                          <span className="rounded-full border border-[#7b7b7b]/45 bg-[#606060]/20 px-2 py-0.5 font-mono text-[10px] tracking-[0.12em] text-[#9c9c9c] uppercase">
                            Active
                          </span>
                        )}
                      </div>
                      <p className="max-w-md font-sans text-xs leading-relaxed text-[#c3c1bb] sm:text-sm">
                        {chapter.summary}
                      </p>
                    </div>
                  </div>

                  <ArrowUpRight
                    className="h-5 w-5 shrink-0 text-[#a4a4a4] transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-[#9c9c9c]"
                    aria-hidden="true"
                  />
                </a>
              );
            })}
          </div>
        </nav>

        <div className="shrink-0 flex flex-wrap items-center justify-between gap-4 border-t border-white/12 pt-5 font-mono text-xs text-[#a4a4a4]">
          <span>Research you can trace. Results you can compare.</span>
          <div className="flex flex-wrap items-center gap-3">
            {isAuthenticated ? (
              <Link
                to="/app"
                onClick={onClose}
                className="inline-flex items-center gap-1.5 rounded-full bg-[#F4F2ED] px-4 py-2 font-sans text-xs font-semibold text-[#0b0b0b] hover:bg-[#9c9c9c]"
              >
                Open Workspace
                <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            ) : (
              <>
                <Link
                  to="/auth/sign-in"
                  onClick={onClose}
                  className="rounded-full border border-white/18 px-3.5 py-2 font-sans text-xs font-medium text-[#E5E2DA] hover:border-[#9c9c9c] hover:text-white"
                >
                  Sign in
                </Link>
                <Link
                  to="/auth/sign-up"
                  onClick={onClose}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#606060] px-4 py-2 font-sans text-xs font-semibold text-white hover:bg-[#7b7b7b]"
                >
                  Create Account
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </>
            )}
          </div>
        </div>
      </div>
    </dialog>
  );
}
