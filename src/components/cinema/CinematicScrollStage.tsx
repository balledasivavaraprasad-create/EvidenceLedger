import { useCallback, useEffect, useRef, useState } from "react";
import { CinematicFrameCanvas } from "@/components/cinema/CinematicFrameCanvas";
import { CinematicVideo } from "@/components/cinema/CinematicVideo";
import { SceneTextOverlay } from "@/components/cinema/SceneTextOverlay";
import { VideoFallback } from "@/components/cinema/VideoFallback";
import {
  CINEMATIC_CHAPTERS,
  mapScrollToVideoProgress,
  VIDEO_MEDIA_CONFIG,
} from "@/data/cinematicScenes";
import { ScrollTrigger, useGSAP } from "@/motion/register";

interface CinematicScrollStageProps {
  onChapterIndexChange: (index: number) => void;
  onSkipToResults: () => void;
  onJumpToPinnedChapter: (chapterIndex: number) => void;
  onDiscoverHow: () => void;
}

/**
 * Unified 4K Scroll-Synchronized Cinema Stage for Chapters 01–05 across
 * Desktop, Tablet, and Phone viewports (`prefers-reduced-motion` gets `VideoFallback`).
 * Zero React re-renders during continuous scroll scrubbing for locked 60/120fps smoothness.
 */
export function CinematicScrollStage({
  onChapterIndexChange,
  onSkipToResults,
  onJumpToPinnedChapter,
  onDiscoverHow,
}: CinematicScrollStageProps) {
  const [reducedMotion, setReducedMotion] = useState(() =>
    typeof window !== "undefined"
      ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
      : false,
  );

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onChange = () => setReducedMotion(mq.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  if (reducedMotion) {
    return (
      <div id="cinematic-film" key="reduced">
        <VideoFallback
          onExploreResults={onSkipToResults}
          onDiscoverHow={onDiscoverHow}
        />
      </div>
    );
  }

  return (
    <PinnedCinemaRuntime
      key="scrub"
      onChapterIndexChange={onChapterIndexChange}
      onSkipToResults={onSkipToResults}
      onJumpToPinnedChapter={onJumpToPinnedChapter}
    />
  );
}

interface PinnedCinemaRuntimeProps {
  onChapterIndexChange: (index: number) => void;
  onSkipToResults: () => void;
  onJumpToPinnedChapter: (chapterIndex: number) => void;
}

function PinnedCinemaRuntime({
  onChapterIndexChange,
  onSkipToResults,
  onJumpToPinnedChapter,
}: PinnedCinemaRuntimeProps) {
  const stageContainerRef = useRef<HTMLDivElement>(null);
  const pinnedStageRef = useRef<HTMLDivElement>(null);
  const scrubberBarRef = useRef<HTMLDivElement>(null);

  const progressRef = useRef(0);
  const listenersRef = useRef<Set<(p: number) => void>>(new Set());
  const lastChapterIdxRef = useRef(0);
  const onChapterChangeRef = useRef(onChapterIndexChange);
  onChapterChangeRef.current = onChapterIndexChange;

  const [stageVisible, setStageVisible] = useState(true);
  const [saveDataVideoTime, setSaveDataVideoTime] = useState(0);

  const subscribeProgress = useCallback((listener: (p: number) => void) => {
    listenersRef.current.add(listener);
    return () => {
      listenersRef.current.delete(listener);
    };
  }, []);

  const isSaveData =
    typeof navigator !== "undefined" &&
    Boolean(
      (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData,
    );

  useEffect(() => {
    const el = stageContainerRef.current;
    if (!el) return;
    const obs = new IntersectionObserver(
      (entries) => setStageVisible(entries[0]?.isIntersecting ?? true),
      { threshold: 0.01 },
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  useGSAP(
    () => {
      if (!stageContainerRef.current || !pinnedStageRef.current) return;

      const applyProgress = (p: number) => {
        progressRef.current = p;

        // 1. Notify imperative subscribers (4K Canvas & smoothstep Liquid Glass layers)
        listenersRef.current.forEach((fn) => fn(p));

        // 2. Drive horizontal bottom scrubber & vertical rail indicator without React renders
        if (scrubberBarRef.current) {
          scrubberBarRef.current.style.transform = `scaleX(${Math.max(0.01, p).toFixed(4)})`;
        }
        document.documentElement.style.setProperty("--el-film-progress", p.toFixed(4));

        // 3. Only notify React state when crossing a chapter boundary (max 5 times total)
        const match = CINEMATIC_CHAPTERS.find(
          (c) => p >= c.scrollWindow[0] && p <= c.scrollWindow[1],
        );
        const nextIdx = match ? match.index : 0;
        if (nextIdx !== lastChapterIdxRef.current) {
          lastChapterIdxRef.current = nextIdx;
          onChapterChangeRef.current(nextIdx);
        }

        if (isSaveData) {
          const vp = mapScrollToVideoProgress(p);
          setSaveDataVideoTime(
            Math.min(VIDEO_MEDIA_CONFIG.durationSec - 0.04, vp * VIDEO_MEDIA_CONFIG.durationSec),
          );
        }
      };

      // Publish the measured scroll position directly. A proxy tween can be
      // reverted independently during font/layout refreshes and leave subscribers stale.
      ScrollTrigger.create({
        trigger: stageContainerRef.current,
        start: "top top",
        end: () => `+=${Math.round(window.innerHeight * VIDEO_MEDIA_CONFIG.pinTravelVh)}`,
        pin: pinnedStageRef.current,
        pinSpacing: true,
        anticipatePin: 1,
        invalidateOnRefresh: true,
        onUpdate: (self) => applyProgress(self.progress),
        onRefresh: (self) => applyProgress(self.progress),
      });

      applyProgress(0);
    },
    { scope: stageContainerRef, dependencies: [isSaveData] },
  );

  return (
    <div
      id="cinematic-film"
      ref={stageContainerRef}
      className="relative bg-[#0b0b0b] text-[#f7f7f7]"
    >
      {/* Semantic anchor markers along vertical travel */}
      <div aria-hidden="true">
        {CINEMATIC_CHAPTERS.map((c) => (
          <div
            key={c.id}
            id={c.id}
            className="pointer-events-none absolute left-0 h-px w-px"
            style={{ top: `${c.scrollWindow[0] * 100}%` }}
          />
        ))}
      </div>

      {/* UNIFIED 4K PINNED CINEMATIC STAGE ACROSS ALL VIEWPORTS */}
      <div
        ref={pinnedStageRef}
        className="relative h-svh w-full overflow-hidden will-change-transform"
      >
        <div className="absolute inset-0 z-0">
          {isSaveData ? (
            <CinematicVideo
              targetTimeSec={saveDataVideoTime}
              isVisible={stageVisible}
              posterSrc={VIDEO_MEDIA_CONFIG.initialPoster}
              posterAlt={CINEMATIC_CHAPTERS[0].posterAlt}
            />
          ) : (
            <CinematicFrameCanvas
              initialProgressRef={progressRef}
              subscribeProgress={subscribeProgress}
              isVisible={stageVisible}
              posterSrc={VIDEO_MEDIA_CONFIG.initialPoster}
              posterAlt={CINEMATIC_CHAPTERS[0].posterAlt}
            />
          )}
        </div>

        <SceneTextOverlay
          initialProgressRef={progressRef}
          subscribeProgress={subscribeProgress}
          stageRef={pinnedStageRef}
          onStartJourney={() => onJumpToPinnedChapter(0)}
          onExploreLedger={onSkipToResults}
        />

        {/* Continuous Subtle Timecode Scrubber Bar */}
        <div className="pointer-events-none absolute right-0 bottom-0 left-0 z-30">
          <div className="h-[2px] w-full bg-white/12">
            <div
              ref={scrubberBarRef}
              className="h-full origin-left bg-[#7b7b7b] will-change-transform"
              style={{ transform: "scaleX(0.01)" }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
