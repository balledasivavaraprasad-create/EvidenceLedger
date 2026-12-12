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
            : "border-[#0E141B]/16 bg-[#EFECE6]/92 text-[#0E141B] shadow-sm backdrop-blur-md"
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
            isDark ? "bg-white/14" : "bg-[#0E141B]/14"
          }`}
        >
          <div
            className="h-full w-full origin-top rounded-full bg-[#3B82F6]"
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
                className="group flex h-5 w-5 items-center justify-center rounded-full"
              >
                <span
                  className={`block rounded-full transition-all duration-300 ${
                    isCurrent
                      ? isDark
                        ? "h-2.5 w-2.5 bg-[#60A5FA] ring-4 ring-[#60A5FA]/20"
                        : "h-2.5 w-2.5 bg-[#2563EB] ring-4 ring-[#2563EB]/20"
                      : isDark
                        ? "h-1.5 w-1.5 bg-white/30 group-hover:scale-125 group-hover:bg-white/80"
                        : "h-1.5 w-1.5 bg-[#0E141B]/25 group-hover:scale-125 group-hover:bg-[#0E141B]/80"
                  }`}
                />
              </button>
            );
          })}
        </div>

        <span className="relative z-10 tabular-nums font-mono text-[10px] tracking-[0.12em] opacity-60">
          08
        </span>
      </div>
    </aside>
  );
}
