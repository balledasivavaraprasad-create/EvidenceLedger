import { ArrowUpRight } from "lucide-react";
import { Link } from "react-router-dom";
import { FOLIO_CHAPTERS, type FolioChapter } from "@/data/chapters";
import { useOptionalAuth } from "@/lib/auth/AuthContext";

interface ChapterNavigationProps {
  activeChapter: FolioChapter;
  onOpenMenu: () => void;
  onSelectChapter: (chapter: FolioChapter) => void;
  onSkipFilm: () => void;
}

const DESKTOP_QUICK_CHAPTERS = FOLIO_CHAPTERS.filter((c) =>
  ["chapter-paper", "chapter-conditions", "chapter-resolution", "comparability"].includes(
    c.id,
  ),
);

/**
 * Calm floating navigation header providing instant chapter jumping, film skip,
 * sign-in modal trigger / product entry, and adaptive dark/light contrast.
 */
export function ChapterNavigation({
  activeChapter,
  onOpenMenu,
  onSelectChapter,
  onSkipFilm,
}: ChapterNavigationProps) {
  const isDark = activeChapter.theme === "dark";
  const auth = useOptionalAuth();
  const isAuthenticated = auth?.status === "authenticated";

  return (
    <header
      data-site-header
      className="fixed top-3 right-0 left-0 z-[var(--z-header)] px-3 sm:top-4 sm:px-6"
    >
      <div
        className={`folio-container flex h-14 items-center justify-between gap-2 rounded-full border px-3.5 transition-colors duration-500 sm:h-16 sm:gap-4 sm:px-6 ${
          isDark
            ? "liquid-glass-pill border-white/16 text-[#F4F2ED]"
            : "border-[#16130f]/14 bg-[#f9f8f6]/90 text-[#16130f] shadow-sm backdrop-blur-md"
        }`}
      >
        <a
          href="#chapter-paper"
          onClick={(e) => {
            e.preventDefault();
            onSelectChapter(FOLIO_CHAPTERS[0]);
          }}
          className="inline-flex min-h-[44px] shrink-0 items-center gap-2"
        >
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
            className="shrink-0"
          >
            <circle
              cx="12"
              cy="12"
              r="9.5"
              stroke="currentColor"
              strokeOpacity="0.35"
              strokeWidth="1.2"
            />
            <path
              d="M7 15.5C9.5 15.5 10.5 8.5 13 8.5C14.8 8.5 15.2 12.2 17.5 12.2"
              stroke={isDark ? "#e28d63" : "#ad4f20"}
              strokeWidth="1.75"
              strokeLinecap="round"
            />
            <circle cx="17.5" cy="12.2" r="1.8" fill={isDark ? "#e28d63" : "#ad4f20"} />
          </svg>
          <span className="font-sans text-base font-semibold tracking-[-0.02em] sm:text-lg">
            EvidenceLedger
          </span>
        </a>

        <nav
          aria-label="Cinematic chapters"
          className="hidden items-center gap-5 font-mono text-[11px] uppercase lg:flex"
        >
          {DESKTOP_QUICK_CHAPTERS.map((item) => {
            const active = item.id === activeChapter.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectChapter(item)}
                className={`min-h-[40px] whitespace-nowrap transition-colors ${
                  active
                    ? isDark
                      ? "text-[#e28d63]"
                      : "text-[#ad4f20]"
                    : isDark
                      ? "text-[#ebe7e2] hover:text-white"
                      : "text-[#5f5243] hover:text-[#16130f]"
                }`}
              >
                {item.navLabel}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2 sm:gap-2.5">
          <button
            type="button"
            onClick={onSkipFilm}
            className={`hidden min-h-[40px] whitespace-nowrap rounded-full px-3 font-mono text-[11px] tracking-[0.06em] uppercase transition-colors md:inline-flex md:items-center ${
              isDark
                ? "text-[#b1a291] hover:text-[#F4F2ED]"
                : "text-[#5f5244] hover:text-[#16130f]"
            }`}
          >
            Skip Film
          </button>

          <button
            type="button"
            onClick={onOpenMenu}
            aria-label="Open full chapter index"
            className={`inline-flex min-h-[40px] shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full border px-3 font-mono text-[11px] tracking-[0.08em] uppercase transition-colors sm:min-h-[44px] sm:gap-2 sm:px-3.5 sm:text-xs ${
              isDark
                ? "border-white/18 bg-white/6 text-[#F4F2ED] hover:border-[#e28d63]"
                : "border-[#16130f]/16 bg-[#16130f]/5 text-[#16130f] hover:border-[#ad4f20]"
            }`}
          >
            <span className="h-1.5 w-1.5 rounded-full bg-[#d9672e]" aria-hidden="true" />
            <span className="hidden sm:inline">Index</span>
            <span className="sm:hidden">Menu</span>
            <span className="tabular-nums opacity-75">{activeChapter.number}/08</span>
          </button>

          <Link
            to={isAuthenticated ? "/app" : "/auth/sign-in"}
            className={`hidden min-h-[40px] whitespace-nowrap rounded-full px-3 font-sans text-xs font-medium transition-colors sm:inline-flex sm:items-center ${
              isDark
                ? "text-[#e3ddd7] hover:text-white"
                : "text-[#4e4337] hover:text-[#16130f]"
            }`}
          >
            {isAuthenticated
              ? `@${auth?.user?.username ?? "workspace"}`
              : "Sign in"}
          </Link>

          <Link
            to={isAuthenticated ? "/app" : "/auth/sign-up"}
            className={`hidden min-h-[42px] shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-4 font-sans text-xs font-semibold transition-colors sm:inline-flex ${
              isDark
                ? "bg-[#F4F2ED] text-[#0c0b09] hover:bg-[#e28d63]"
                : "bg-[#16130f] text-[#F4F2ED] hover:bg-[#ad4f20]"
            }`}
          >
            <span>{isAuthenticated ? "Open Ledger" : "Create Account"}</span>
            <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </div>
    </header>
  );
}
