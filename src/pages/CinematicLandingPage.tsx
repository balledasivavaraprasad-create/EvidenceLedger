import { memo, useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ChapterNavigation } from "@/components/cinema/ChapterNavigation";
import { useOptionalAuth } from "@/lib/auth/AuthContext";
import { CinematicScrollStage } from "@/components/cinema/CinematicScrollStage";
import { FinalCTA } from "@/components/cinema/FinalCTA";
import { InteractiveProofSpecimen } from "@/components/cinema/InteractiveProofSpecimen";
import { SceneProgressIndicator } from "@/components/cinema/SceneProgressIndicator";
import { FolioIndexDialog } from "@/components/layout/FolioIndexDialog";
import { PreloaderVeil } from "@/components/layout/PreloaderVeil";
import { CINEMATIC_CHAPTERS, VIDEO_MEDIA_CONFIG } from "@/data/cinematicScenes";
import { FOLIO_CHAPTERS, type FolioChapter } from "@/data/chapters";
import { gsap, registerMotion, ScrollTrigger, useGSAP } from "@/motion/register";
import { useFontsReady } from "@/motion/useFontsReady";
import { ComparabilitySection } from "@/sections/landing/ComparabilitySection";
import { MethodologySection } from "@/sections/landing/MethodologySection";

registerMotion();

const MemoCinematicScrollStage = memo(CinematicScrollStage);
const MemoComparabilitySection = memo(ComparabilitySection);
const MemoMethodologySection = memo(MethodologySection);
const MemoFinalCTA = memo(FinalCTA);

export function CinematicLandingPage() {
  const navigate = useNavigate();
  const auth = useOptionalAuth();
  const fontsReady = useFontsReady();
  const rootRef = useRef<HTMLDivElement>(null);

  const [activeFilmChapterIdx, setActiveFilmChapterIdx] = useState(0);
  const [activeTailChapterId, setActiveTailChapterId] = useState<string | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);

  const activeChapter =
    (activeTailChapterId
      ? FOLIO_CHAPTERS.find((c) => c.id === activeTailChapterId)
      : FOLIO_CHAPTERS[activeFilmChapterIdx]) ?? FOLIO_CHAPTERS[0];

  useEffect(() => {
    if (fontsReady) {
      ScrollTrigger.refresh();
    }
  }, [fontsReady]);

  useGSAP(() => {
    const media = gsap.matchMedia();
    media.add("(prefers-reduced-motion: no-preference)", () => {
      gsap.from(".studio-masthead h1 > span", { y: 28, opacity: 0.2, duration: 0.85, stagger: 0.12, ease: "power3.out", clearProps: "transform,opacity" });
      gsap.utils.toArray<HTMLElement>("#proof-specimen, #comparability, #methodology").forEach((section) => {
        gsap.from(section.querySelector("h2"), {
          y: 24, opacity: 0.65, duration: 0.7, ease: "power3.out",
          scrollTrigger: { trigger: section, start: "top 85%", once: true },
        });
      });
    });
    return () => media.revert();
  }, { scope: rootRef });

  // Track unpinned lower product chapters (06 Comparability, 07 Methodology, 08 CTA)
  useGSAP(
    () => {
      if (!rootRef.current) return;
      const tailIds = ["proof-specimen", "comparability", "methodology", "invitation"];

      const triggers = tailIds
        .map((id) => {
          const el = document.getElementById(id);
          if (!el) return null;
          return ScrollTrigger.create({
            trigger: el,
            start: "top 48%",
            end: "bottom 48%",
            onEnter: () => setActiveTailChapterId(id),
            onEnterBack: () => setActiveTailChapterId(id),
            onLeaveBack: () => {
              if (id === "comparability") setActiveTailChapterId(null);
            },
          });
        })
        .filter((t): t is ScrollTrigger => t !== null);

      return () => triggers.forEach((t) => t.kill());
    },
    { scope: rootRef, dependencies: [fontsReady] },
  );

  const jumpToFilmChapter = useCallback((chapterIdx: number) => {
    setMenuOpen(false);
    const chapter =
      CINEMATIC_CHAPTERS[Math.max(0, Math.min(CINEMATIC_CHAPTERS.length - 1, chapterIdx))];
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (reduced) {
      const target = document.getElementById(chapter.id);
      target?.scrollIntoView({ behavior: "auto", block: "start" });
      return;
    }

    const filmContainer = document.getElementById("cinematic-film");
    if (!filmContainer) return;

    const pinTravel = window.innerHeight * VIDEO_MEDIA_CONFIG.pinTravelVh;
    const midNorm =
      chapterIdx === CINEMATIC_CHAPTERS.length - 1
        ? 0.92
        : (chapter.scrollWindow[0] + chapter.scrollWindow[1]) * 0.5;
    const targetY = filmContainer.offsetTop + midNorm * pinTravel;

    gsap.to(window, {
      duration: 0.9,
      scrollTo: { y: Math.max(0, targetY) },
      ease: "power3.inOut",
    });
  }, []);

  const scrollToElementId = useCallback((id: string) => {
    setMenuOpen(false);
    const el = document.getElementById(id);
    if (!el) return;

    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      el.scrollIntoView({ behavior: "auto", block: "start" });
      return;
    }

    gsap.to(window, {
      duration: 0.95,
      scrollTo: { y: el, offsetY: 0 },
      ease: "power3.inOut",
    });
  }, []);

  const handleSelectChapter = useCallback(
    (chapter: FolioChapter) => {
      const filmIdx = CINEMATIC_CHAPTERS.findIndex((c) => c.id === chapter.id);
      if (filmIdx !== -1) {
        jumpToFilmChapter(filmIdx);
      } else {
        scrollToElementId(chapter.id);
      }
    },
    [jumpToFilmChapter, scrollToElementId],
  );

  const handleChapterIndexChange = useCallback((idx: number) => {
    setActiveTailChapterId(null);
    setActiveFilmChapterIdx(idx);
  }, []);

  const handleSkipToResults = useCallback(
    () => scrollToElementId("comparability"),
    [scrollToElementId],
  );
  const handleDiscoverHow = useCallback(
    () => scrollToElementId("methodology"),
    [scrollToElementId],
  );
  const handleEnterWorkspace = useCallback(() => {
    if (auth?.status === "authenticated") {
      navigate("/app");
    } else {
      navigate("/auth/sign-up");
    }
  }, [auth?.status, navigate]);

  return (
    <div ref={rootRef} className="studio-folio relative min-h-dvh bg-[#0b0b0b] text-[#F4F2ED]">
      <PreloaderVeil />

      <a href="#main-content" className="skip-link visually-hidden">
        Skip to content
      </a>

      <ChapterNavigation
        activeChapter={activeChapter}
        onOpenMenu={() => setMenuOpen(true)}
        onSelectChapter={handleSelectChapter}
        onSkipFilm={handleSkipToResults}
      />

      <SceneProgressIndicator
        activeChapter={activeChapter}
        isPastFilm={Boolean(activeTailChapterId)}
        onSelectChapter={handleSelectChapter}
      />

      <FolioIndexDialog
        open={menuOpen}
        activeChapterId={activeChapter.id}
        onClose={() => setMenuOpen(false)}
        onSelectChapter={handleSelectChapter}
      />

      <main id="main-content" tabIndex={-1} className="relative outline-none">
        <MemoCinematicScrollStage
          onChapterIndexChange={handleChapterIndexChange}
          onSkipToResults={handleSkipToResults}
          onJumpToPinnedChapter={jumpToFilmChapter}
          onDiscoverHow={handleDiscoverHow}
        />

        <InteractiveProofSpecimen />
        <MemoComparabilitySection />
        <MemoMethodologySection />
        <MemoFinalCTA
          onExploreLedger={handleEnterWorkspace}
          onDiscoverHow={handleDiscoverHow}
        />
      </main>
    </div>
  );
}
