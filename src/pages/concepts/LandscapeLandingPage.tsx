import { prefetchSignUp } from "@/lib/auth/signUpRoute";
import { prefetchSignIn } from "@/lib/auth/signInRoute";
import { QuestionWorkshop, ReviewSignals } from "@/components/public/ResearchTools";
import "@/pages/public/public-research.css";
import { BrandMark } from "@/components/ui/BrandMark";
import { useEffect, useRef, useState, type CSSProperties } from "react";
import { Link } from "react-router-dom";
import { ArrowDown, ArrowUpRight, ChevronDown, User } from "@/components/icons";
import { gsap, ScrollTrigger, useGSAP } from "@/motion/register";
import "./landscape.css";

const ART = "/images/landscape-concept/";
const STEPS = [
  { title: "Ask a focused question.", text: "Start with what you want to understand. Explore the literature with Quick or Deep Research." },
  { title: "Follow the source.", text: "Inspect the passage behind a claim, with its source location and experimental conditions when available." },
  { title: "Compare in context.", text: "Keep hardware, workloads and reported limitations in view before drawing a comparison." },
];
const TILES = [[0, 0], [1, 1], [2, 0], [2, 2], [0, 3], [1, 4]];


function Landscape({ className = "", eager = false }: { className?: string; eager?: boolean }) {
  return <picture className={className} aria-hidden="true"><source media="(max-width: 700px)" srcSet={ART + "alpine-portrait.webp"} /><img src={ART + "alpine-light.webp"} width="1536" height="1024" alt="" loading={eager ? "eager" : "lazy"} fetchPriority={eager ? "high" : "auto"} decoding="async" /></picture>;
}

function Cloud({ className = "" }: { className?: string }) {
  return <img className={"concept-cloud " + className} src={ART + "cloud.webp"} width="960" height="640" alt="" aria-hidden="true" decoding="async" />;
}

function Tiles({ className = "" }: { className?: string }) {
  return <div className={"concept-tiles " + className} aria-hidden="true">{TILES.map(([x, y], i) => <span key={i} style={{ "--tile-x": x, "--tile-y": y } as CSSProperties}><i /></span>)}</div>;
}

export function LandscapeLandingPage() {
  const rootRef = useRef<HTMLDivElement>(null);
  useEffect(() => { const timer = window.setTimeout(prefetchSignIn, 900); return () => window.clearTimeout(timer); }, []);
  useEffect(() => {
    const link = rootRef.current?.querySelector('a[href="/auth/sign-up"]');
    if (!link || typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting)) { prefetchSignUp(); observer.disconnect(); }
    }, { rootMargin: "400px" });
    observer.observe(link);
    return () => observer.disconnect();
  }, []);
  const processRef = useRef<HTMLElement>(null);
  const clipRef = useRef<HTMLDivElement>(null);
  const trackRef = useRef<HTMLOListElement>(null);
  const processTriggerRef = useRef<ScrollTrigger | null>(null);
  const jumpRef = useRef<gsap.core.Tween | null>(null);
  const refreshTimerRef = useRef(0);
  const [activeStep, setActiveStep] = useState(0);

  useEffect(() => {
    const previous = document.title;
    document.title = "EvidenceLedger — A clearer view of the evidence";
    const cancelJump = () => jumpRef.current?.kill();
    const cancelOnKey = (event: KeyboardEvent) => {
      if (["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", " ", "Escape", "Tab"].includes(event.key)) cancelJump();
    };
    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    preference.addEventListener("change", cancelJump);
    window.addEventListener("wheel", cancelJump, { passive: true });
    window.addEventListener("touchstart", cancelJump, { passive: true });
    window.addEventListener("keydown", cancelOnKey);
    return () => {
      document.title = previous; cancelJump(); window.clearTimeout(refreshTimerRef.current);
      preference.removeEventListener("change", cancelJump);
      window.removeEventListener("wheel", cancelJump);
      window.removeEventListener("touchstart", cancelJump);
      window.removeEventListener("keydown", cancelOnKey);
    };
  }, []);

  useGSAP(() => {
    const media = gsap.matchMedia();
    media.add("(prefers-reduced-motion: no-preference)", () => {
      const intro = gsap.timeline({ defaults: { ease: "power3.out" } });
      intro.from(".concept-nav", { y: -14, opacity: 0, duration: .65 })
        .from(".concept-hero-copy", { y: 26, opacity: 0, duration: .9 }, .1)
        .from(".concept-cloud--left", { x: -55, opacity: 0, duration: 1.2 }, 0)
        .from(".concept-cloud--right", { x: 55, opacity: 0, duration: 1.2 }, 0);
      gsap.to(".concept-hero-landscape", { yPercent: 11, ease: "none", scrollTrigger: { trigger: ".concept-hero", start: "top top", end: "bottom top", scrub: .45 } });
      gsap.utils.toArray<HTMLElement>(".concept-tiles").forEach(group => gsap.from(group.querySelectorAll("i"), { y: 22, scale: .92, opacity: 0, stagger: .065, duration: .85, ease: "folioEditorial", scrollTrigger: { trigger: group, start: "top 96%", once: true } }));
      gsap.to(".concept-hero .concept-tiles", { yPercent: -14, ease: "none", scrollTrigger: { trigger: ".concept-hero", start: "top top", end: "bottom top", scrub: .6 } });
      gsap.to(".concept-hero-copy", { y: -65, ease: "none", scrollTrigger: { trigger: ".concept-hero", start: "top top", end: "bottom top", scrub: .5 } });
      gsap.to(".concept-cloud--left", { xPercent: -14, yPercent: -20, ease: "none", scrollTrigger: { trigger: ".concept-hero", start: "top top", end: "bottom top", scrub: .6 } });
      gsap.to(".concept-cloud--right", { xPercent: 14, yPercent: -12, ease: "none", scrollTrigger: { trigger: ".concept-hero", start: "top top", end: "bottom top", scrub: .6 } });
      gsap.from(".concept-ticket", { y: 55, stagger: .08, opacity: .1, ease: "none", scrollTrigger: { trigger: ".concept-tickets", start: "top 95%", end: "top 65%", scrub: .45 } });
      gsap.fromTo(".concept-forest", { y: 80 }, { y: -55, ease: "none", scrollTrigger: { trigger: ".concept-canopy", start: "top bottom", end: "bottom top", scrub: .6 } });
      gsap.utils.toArray<HTMLElement>(".concept-resource-section > div").forEach((surface) => gsap.from(surface, { opacity: .2, y: 20, scale: .985, duration: .72, ease: "folioEditorial", scrollTrigger: { trigger: surface, start: "top 85%", once: true } }));
      gsap.to(".concept-process-cloud", { xPercent: 28, ease: "none", scrollTrigger: { trigger: ".concept-process", start: "top bottom", end: "bottom top", scrub: .8 } });
      gsap.from(".concept-invitation-glass", { y: 65, opacity: .25, ease: "none", scrollTrigger: { trigger: ".concept-invitation", start: "top 85%", end: "top 30%", scrub: .5 } });
    });
    media.add("(min-width: 900px) and (prefers-reduced-motion: no-preference)", () => {
      const clip = clipRef.current;
      const track = trackRef.current;
      if (!clip || !track || !processRef.current) return;
      const tween = gsap.to(track, {
        x: () => -(track.scrollWidth - clip.clientWidth), ease: "none",
        scrollTrigger: {
          trigger: processRef.current, start: "top top", end: () => "+=" + Math.round(clip.clientWidth * 1.8),
          pin: true, scrub: .5, invalidateOnRefresh: true,
          onUpdate: (self) => setActiveStep(Math.round(self.progress * (STEPS.length - 1))),
        },
      });
      processTriggerRef.current = tween.scrollTrigger ?? null;
      return () => { processTriggerRef.current = null; };
    });
    media.add("(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)", () => {
      const hero = rootRef.current?.querySelector<HTMLElement>(".concept-hero");
      if (!hero) return;
      const tiles = Array.from(hero.querySelectorAll<HTMLElement>(".concept-tiles span"));
      const landscape = hero.querySelector(".concept-hero-landscape img");
      if (landscape) gsap.set(landscape, { scale: 1.025 });
      const layers = [...tiles, ...(landscape ? [landscape] : [])];
      const moves = layers.map((layer, i) => ({ x: gsap.quickTo(layer, "x", { duration: .8, ease: "power3.out" }), y: gsap.quickTo(layer, "y", { duration: .8, ease: "power3.out" }), depth: i < tiles.length ? 12 + (i % 3) * 4 : 6 }));
      let frame = 0;
      let px = 0, py = 0;
      const update = () => { frame = 0; moves.forEach((move) => { move.x(px * move.depth); move.y(py * move.depth); }); };
      const pointer = (event: PointerEvent) => { if (event.pointerType !== "mouse") return; const rect = hero.getBoundingClientRect(); px = (event.clientX - rect.left) / rect.width - .5; py = (event.clientY - rect.top) / rect.height - .5; if (!frame) frame = requestAnimationFrame(update); };
      const reset = () => { px = 0; py = 0; update(); };
      hero.addEventListener("pointermove", pointer, { passive: true });
      hero.addEventListener("pointerleave", reset);
      return () => { cancelAnimationFrame(frame); hero.removeEventListener("pointermove", pointer); hero.removeEventListener("pointerleave", reset); };
    });
    const refresh = () => { if (rootRef.current) ScrollTrigger.refresh(); };
    void document.fonts.ready.then(refresh);
    return () => { media.revert(); };
  }, { scope: rootRef });

  const focusHeading = (id: string) => {
    const heading = document.getElementById(id);
    heading?.focus({ preventScroll: true });
  };

  const jumpTo = (id: string) => {
    jumpRef.current?.kill();
    const target = document.getElementById(id);
    if (!target) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      target.scrollIntoView({ block: "start", behavior: "instant" });
      focusHeading(id);
      return;
    }
    jumpRef.current = gsap.to(window, { scrollTo: { y: target, offsetY: 32, autoKill: false }, duration: .85, ease: "power3.inOut", onComplete: () => focusHeading(id) });
  };

  const selectStep = (index: number) => {
    jumpRef.current?.kill();
    const trigger = processTriggerRef.current;
    if (trigger) {
      jumpRef.current = gsap.to(window, { scrollTo: { y: trigger.start + (trigger.end - trigger.start) * index / (STEPS.length - 1), autoKill: false }, duration: .7, ease: "power3.inOut", onComplete: () => focusHeading("concept-step-" + index) });
    } else {
      const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      clipRef.current?.scrollTo({ left: (trackRef.current?.children[index] as HTMLElement | undefined)?.offsetLeft ?? 0, behavior: reduced ? "instant" : "smooth" });
      setActiveStep(index);
    }
  };

  return (
    <div className="landscape-concept" ref={rootRef}>
      <a href="#concept-main" className="skip-link visually-hidden">Skip to content</a>
      <header className="concept-header">
        <nav className="concept-nav" aria-label="EvidenceLedger">
          <a className="concept-brand" href="#concept-opening" onClick={(event) => { event.preventDefault(); jumpTo("concept-opening"); }}><BrandMark /><span>EvidenceLedger</span></a>
          <Link to="/research-guide" className="concept-header-resource">Research guide</Link>
          <Link to="/methodology" className="concept-header-resource">Methodology</Link>
          <Link to="/auth/sign-in" className="concept-sign-in" onPointerEnter={prefetchSignIn} onFocus={prefetchSignIn} onPointerDown={prefetchSignIn} aria-label="Sign in"><User size={18} aria-hidden="true" /><span>Sign in</span></Link>
          <a className="concept-button concept-nav-cta" href="#concept-sample-heading" onClick={(event) => { event.preventDefault(); jumpTo("concept-sample-heading"); }}>Try a sample <ArrowUpRight size={15} aria-hidden="true" /></a>
        </nav>
      </header>
      <main id="concept-main">
        <section className="concept-hero" aria-labelledby="concept-opening">
          <Landscape className="concept-hero-landscape" eager />
          <Cloud className="concept-cloud--left" /><Cloud className="concept-cloud--right" />
          <div className="concept-hero-copy">
            <h1 id="concept-opening" tabIndex={-1}>A clearer view<br />of the evidence.</h1>
            <p>Explore the research. Follow the sources.<br className="concept-desktop-break" /> Understand what the findings actually mean.</p>
            <div className="concept-hero-actions"><a className="concept-button concept-hero-cta" href="#concept-sample-heading" onClick={(event) => { event.preventDefault(); jumpTo("concept-sample-heading"); }}>Follow a claim <ArrowDown size={16} aria-hidden="true" /></a><Link to="/auth/sign-in" className="concept-button concept-secondary-cta" data-control onPointerEnter={prefetchSignIn} onFocus={prefetchSignIn} onPointerDown={prefetchSignIn}>Sign in <ArrowUpRight size={16} aria-hidden="true" /></Link></div>
          </div>
          <Tiles className="concept-tiles--left" /><Tiles className="concept-tiles--right" />
          <a className="concept-scroll-cue" href="#concept-overview-heading" onClick={(event) => { event.preventDefault(); jumpTo("concept-overview-heading"); }}>A little perspective <ArrowDown size={15} aria-hidden="true" /></a>
        </section>

        <section className="concept-overview" aria-labelledby="concept-overview-heading">
          <h2 id="concept-overview-heading" tabIndex={-1}>Good research connects<br />the finding to the source.</h2>
          <div className="concept-tickets">
            <article className="concept-ticket"><span>The finding</span><h3>What was<br />reported?</h3><p>Read the claim in its research context.</p></article>
            <article className="concept-ticket"><span>The source</span><h3>Where did<br />it come from?</h3><p>Go back to the supporting passage.</p></article>
            <article className="concept-ticket"><span>The conditions</span><h3>When does<br />it hold?</h3><p>Keep the setup and limitations in view.</p></article>
          </div>
          <div className="concept-canopy" aria-hidden="true">
            <img className="concept-forest" src={ART + "forest.webp"} alt="" width="1000" height="667" loading="lazy" decoding="async" />
            <div className="concept-provenance-strip"><span>Original passages</span><span>Experimental context</span><span>Review history</span></div>
            <Tiles className="concept-tiles--outline concept-tiles--left" /><Tiles className="concept-tiles--outline concept-tiles--right" />
          </div>
        </section>

        <section className="concept-sample" aria-labelledby="concept-sample-heading">
          <div className="concept-section-heading"><p>Static example</p><h2 id="concept-sample-heading" tabIndex={-1}>One claim.<br />A source you can open.</h2></div>
          <div className="concept-specimen">
            <p className="concept-question">How does KV-cache paging affect LLM serving throughput?</p>
            <p className="concept-finding">Kwon et al. report that vLLM reduces KV-cache memory waste and achieves 2–4× higher serving throughput than the evaluated baselines at comparable latency.</p>
            <details className="concept-source" onToggle={() => { window.clearTimeout(refreshTimerRef.current); refreshTimerRef.current = window.setTimeout(() => ScrollTrigger.refresh(), 400); }}>
              <summary><span>Kwon et al., SOSP 2023</span><span className="concept-source-action">Read source <ChevronDown size={17} aria-hidden="true" /></span></summary>
              <div role="region" aria-label="Supporting passage" className="concept-source-content">
                <p>Supporting passage · Abstract</p>
                <blockquote>“vLLM improves the throughput of popular LLMs by 2–4× with the same level of latency”</blockquote>
                <a href="https://arxiv.org/abs/2309.06180" target="_blank" rel="noopener noreferrer">Read the original paper <ArrowUpRight size={15} aria-hidden="true" /></a>
              </div>
            </details>
            <p className="concept-scope">The finding is a paraphrase; the passage is an excerpt from the abstract. Gains depend on model, hardware and workload. These measurements have not been independently reproduced here.</p>
          </div>
        </section>

        <section className="concept-resource-section" aria-labelledby="review-signals-heading"><div><div className="concept-resource-intro"><h2 id="review-signals-heading">Know what a check actually means.</h2><p>A source match, a structural check and a human review tell you different things. Explore the distinction before you rely on a result.</p><Link className="public-primary-link" to="/methodology">Read the methodology <ArrowUpRight size={16} aria-hidden="true" /></Link></div><ReviewSignals /></div></section>
        <section className="concept-resource-section concept-resource-section--question" aria-labelledby="question-workshop-heading"><div><div className="concept-resource-intro"><h2 id="question-workshop-heading">Shape your next question.</h2><p>Start with an outcome. Add the conditions that matter. Take the prepared question into your workspace when you are ready.</p><Link className="public-primary-link" to="/research-guide">Explore the research guide <ArrowUpRight size={16} aria-hidden="true" /></Link></div><QuestionWorkshop /></div></section>

        <section className="concept-process" ref={processRef} aria-labelledby="concept-process-heading">
          <Cloud className="concept-process-cloud" />
          <div className="concept-process-heading"><p>Keep your judgment in the loop.</p><h2 id="concept-process-heading">From a question<br />to a considered answer.</h2></div>
          <div className="concept-process-clip" ref={clipRef} onScroll={() => {
            if (processTriggerRef.current || !clipRef.current || !trackRef.current) return;
            const first = trackRef.current.children[0] as HTMLElement;
            setActiveStep(Math.min(STEPS.length - 1, Math.round(clipRef.current.scrollLeft / first.offsetWidth)));
          }}>
            <ol className="concept-process-track" ref={trackRef}>
              {STEPS.map((step, index) => <li className="concept-step" key={step.title}><span className="concept-step-number" aria-hidden="true">{index + 1}</span><div className="concept-step-copy"><h3 id={"concept-step-" + index} tabIndex={-1}>{step.title}</h3><p>{step.text}</p></div></li>)}
            </ol>
          </div>
          <nav className="concept-step-nav" aria-label="Research steps">{STEPS.map((step, index) => <button key={step.title} type="button" aria-current={activeStep === index ? "step" : undefined} onClick={() => selectStep(index)} aria-label={"Step " + (index + 1) + ": " + step.title}><span>{index + 1}</span><span className="concept-step-nav-label">{step.title.replace(".", "")}</span></button>)}</nav>
        </section>

        <section className="concept-invitation" aria-labelledby="concept-invitation-heading">
          <Landscape className="concept-closing-landscape" />
          <div className="concept-invitation-glass"><h2 id="concept-invitation-heading">Let the evidence<br />shape your next question.</h2><p>A place to explore, inspect and think more clearly.</p><Link className="concept-button" to="/auth/sign-up" onPointerEnter={prefetchSignUp} onFocus={prefetchSignUp} onPointerDown={prefetchSignUp}>Start your research <ArrowUpRight size={16} aria-hidden="true" /></Link></div>
        </section>
      </main>
      <footer className="concept-footer"><Link className="concept-brand" to="/"><BrandMark /><span>EvidenceLedger</span></Link><p>Research, in context.</p><div><a href="#concept-sample-heading" onClick={(event) => { event.preventDefault(); jumpTo("concept-sample-heading"); }}>Read the sample</a><Link to="/auth/sign-in">Sign in</Link><Link to="/methodology">Methodology</Link></div></footer>
    </div>
  );
}
