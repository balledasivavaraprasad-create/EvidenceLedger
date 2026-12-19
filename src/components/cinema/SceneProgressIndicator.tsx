import { FOLIO_CHAPTERS, type FolioChapter } from "@/data/chapters";

interface SceneProgressIndicatorProps {
  activeChapter: FolioChapter;
  isPastFilm: boolean;
  onSelectChapter: (chapter: FolioChapter) => void;
}

/**
 * Slim desktop vertical rail displaying continuous film scrub progress (01..08)
 * with instant one-click chapter teleportation. Uses `--el-film-progress` CSS var
 * so continuous scroll updates never trigger full-tree React re-renders.
 */
export function SceneProgressIndicator({
  activeChapter,
  isPastFilm,
  onSelectChapter,
}: SceneProgressIndicatorProps) {
  const isDark = activeChapter.theme === "dark";

  return (
    <aside
      aria-label="Cinematic chapter progress"
      className="pointer-events-none fixed top-1/2 right-3.5 z-[var(--z-rail)] hidden -translate-y-1/2 flex-col items-end gap-2 xl:right-5 xl:flex"
    >
      <div
        className={`pointer-events-auto relative flex flex-col items-center gap-2.5 rounded-full border px-2 py-3 ${
          isDark
            ? "border-white/18 text-[#F4F2ED]"
            : "border-[#131313]/16 bg-[#EFECE6]/92 text-[#131313] shadow-sm backdrop-blur-md"
        }`}
      >
        {isDark && (
          <div
            aria-hidden="true"
            className="liquid-glass-pill pointer-events-none absolute inset-0 -z-10 rounded-full"
          />
        )}
        <span className="relative z-10 tabular-nums font-mono text-[10px] tracking-[0.12em] opacity-85">
          {activeChapter.number}
        </span>

        <div
          aria-hidden="true"
          className={`relative z-10 h-12 w-[2px] overflow-hidden rounded-full ${
            isDark ? "bg-white/14" : "bg-[#131313]/14"
          }`}
        >
          <div
            className="h-full w-full origin-top rounded-full bg-[#7b7b7b]"
            style={{
              transform: isPastFilm
                ? "scaleY(1)"
                : "scaleY(clamp(0.06, var(--el-film-progress, 0.06), 1))",
            }}
          />
        </div>

        <div className="relative z-10 flex flex-col items-center gap-1.5">
          {FOLIO_CHAPTERS.map((chapter) => {
            const isCurrent = chapter.id === activeChapter.id;
            return (
              <button
                key={chapter.id}
                type="button"
                onClick={() => onSelectChapter(chapter)}
                aria-label={`Jump to ${chapter.number}: ${chapter.title}`}
                aria-current={isCurrent ? "location" : undefined}
                title={`${chapter.number} · ${chapter.title}`}
                className="group relative flex h-5 w-5 items-center justify-center rounded-full"
              >
                <span
                  aria-hidden="true"
                  className={`pointer-events-none absolute right-7 whitespace-nowrap rounded-md px-2 py-0.5 font-mono text-[10px] tracking-[0.06em] opacity-0 transition-opacity duration-150 group-hover:opacity-100 group-focus-visible:opacity-100 ${
                    isDark
                      ? "border border-white/15 bg-[#121212]/95 text-[#F5F3EE]"
                      : "border border-[#D9D7D0] bg-[#FCFBF8]/95 text-[#171717] shadow-sm"
                  }`}
                >
                  {chapter.number} · {chapter.title}
                </span>
                <span
                  className={`block rounded-full transition-all duration-300 ${
                    isCurrent
                      ? isDark
                        ? "h-2.5 w-2.5 bg-[#898989] ring-4 ring-[#898989]/20"
                        : "h-2.5 w-2.5 bg-[#555555] ring-4 ring-[#555555]/20"
                      : isDark
                        ? "h-1.5 w-1.5 bg-white/30 group-hover:scale-125 group-hover:bg-white/80"
                        : "h-1.5 w-1.5 bg-[#171717]/25 group-hover:scale-125 group-hover:bg-[#171717]/80"
                  }`}
                />
              </button>
            );
          })}
        </div>

        <span className="relative z-10 tabular-nums font-mono text-[10px] tracking-[0.12em] opacity-60">
          {FOLIO_CHAPTERS.at(-1)?.number}
        </span>
      </div>
    </aside>
  );
}
