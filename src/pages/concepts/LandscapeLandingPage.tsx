import { Observatory, QuestionDeck } from "./FieldChapters";
import "./opening.css";
import { prefetchSignUp } from "@/lib/auth/signUpRoute";
import { prefetchSignIn } from "@/lib/auth/signInRoute";
import { QuestionWorkshop, ReviewSignals } from "@/components/public/ResearchTools";
import "@/pages/public/public-research.css";
import { BrandMark } from "@/components/ui/BrandMark";
import { useEffect, useRef, useState } from "react";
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
const PLATES = [
  ["The finding", "Read a reported result in context.", "#concept-sample-heading"],
  ["The source", "See how EvidenceLedger checks citations.", "/methodology"],
  ["The conditions", "Choose the variables that shape your question.", "/research-guide"],
];

function Cloud({ className = "" }: { className?: string }) {
  return <img className={"concept-cloud " + className} src={ART + "cloud.webp"} width="960" height="640" alt="" aria-hidden="true" decoding="async" />;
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
        .from(".concept-hero-copy h1 span", { yPercent: 108, rotate: 3, duration: 1, stagger: .09, ease: "power4.out" }, .04)
        .from(".concept-hero-copy > p, .concept-hero-actions", { y: 18, opacity: 0, stagger: .08, duration: .7 }, .31);
      intro.from(".folio-pan img", { scale: 1.085, duration: 2.65, ease: "power3.out" }, 0)
        .from(".concept-nav > a:not(.concept-button)", { y: -8, duration: .72, stagger: .055 }, 0)
        .from(".concept-scroll-cue", { scale: .92, duration: .85 }, .42);
      const camera = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: { trigger: "#opening-stage", start: "top top", end: "bottom top", scrub: .55, toggleClass: "camera-moving" },
      });
      camera.to(".folio-camera", { scale: 1.19, duration: 1 })
        .to(".concept-scroll-cue", { y: 16, opacity: 0, duration: .17 }, 0)
        .to(".concept-hero-copy", { yPercent: -18, duration: .72 }, 0);
      gsap.utils.toArray<HTMLElement>("section:not(.concept-hero,.concept-invitation) h2").forEach(heading => {
        gsap.from(heading, { clipPath: "inset(0 0 100% 0)", y: 22, duration: .9, ease: "power3.out",
          scrollTrigger: { trigger: heading, start: "top 95%", once: true } });
      });
      gsap.utils.toArray<HTMLElement>(".plate-link").forEach((link, index) => {
        // Keep the hit area stationary as the artwork and caption settle.
        const reveal = gsap.timeline({
          defaults: { ease: "sine.out" },
          scrollTrigger: {
            trigger: link,
            start: () => "top " + (window.innerWidth > 720 ? 97 - index * 4 : 96) + "%",
            end: "top 27%", toggleClass: "plate-moving", scrub: .82, invalidateOnRefresh: true,
          },
        });
        reveal.from(link.querySelector(".plate-frame"), {
          y: 60, scale: .86, transformOrigin: "center top", duration: 1,
        }, 0).from(link.querySelector("img"), { scale: 1.19, duration: 1.15 }, 0)
          .from(link.querySelector(".plate-caption"), { y: 24, duration: .65 }, .34);
      });
      const night = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: { trigger: ".observatory", start: "top bottom", end: "bottom top", scrub: .35 },
      });
      night.from(".night-sky img", { scale: 1.32, transformOrigin: "80% 35%", duration: 1 })
        .fromTo(".night-sky svg", { rotation: -65 }, { rotation: 95, duration: 1 }, 0)
        .from(".night-copy", { y: 72, duration: .47 }, 0)
        .from(".night-sky", { clipPath: "circle(20% at 78% 30%)", duration: .46 }, 0);
      const leaves = gsap.timeline({
        scrollTrigger: { trigger: ".field-deck", start: "top 95%", end: "top 6%", scrub: .85 },
      });
      leaves.from(".specimen-leaf", {
        xPercent: i => [0,-29,27][i], yPercent: i => 72 + i * 16,
        rotation: i => [3,-13,15][i], scale: .8, stagger: .13, duration: 1.3, ease: "sine.out",
      }).from(".deck-copy", { y: 65, duration: .85, ease: "power2.out" }, .12);
      gsap.to(".specimens", { rotate: -7, yPercent: -12, ease: "none",
        scrollTrigger: { trigger: ".field-deck", start: "center center", end: "bottom top", scrub: .5 } });
      gsap.from(".concept-footer > *", { y: 18, stagger: .06, duration: .6, ease: "power3.out",
        scrollTrigger: { trigger: ".concept-footer", start: "top 99%", toggleActions: "play none none reverse" } });
      const archive = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: { trigger: ".concept-invitation", start: "top bottom", end: "bottom bottom", scrub: .35 },
      });
      archive.from(".archive-window", { clipPath: "inset(0% 26% 0% 26% round 48% 48% 0% 0%)", duration: .78 })
        .from(".archive-art", { scale: 1.28, transformOrigin: "80% 43%", duration: 1 }, 0)
        .from(".concept-invitation-glass > *", { y: 45, opacity: 0, stagger: .055, duration: .35 }, .48);
      gsap.from(".concept-finding mark", { backgroundSize: "0% 100%", ease: "none",
        scrollTrigger: { trigger: ".concept-finding", start: "top 82%", end: "center 53%", scrub: .25 } });
      gsap.from(".concept-specimen", { y: 36, opacity: 0, duration: .7, ease: "power3.out", scrollTrigger: { trigger: ".concept-specimen", start: "top 97%", once: true } });
      gsap.utils.toArray<HTMLElement>(".plate-frame").forEach(frame => {
        gsap.to(frame.querySelector("img"), {
          yPercent: -3, ease: "none",
          scrollTrigger: {trigger: frame, start: "top 40%", end: "bottom top", scrub: .6},
        });
      });
      gsap.utils.toArray<HTMLElement>(".concept-resource-section > div").forEach((surface) => gsap.from(surface.children, { y: 54, stagger: .16, duration: .85, ease: "power3.out", scrollTrigger: { trigger: surface, start: "top 95%", end: "top 54%", scrub: .32 } }));
      gsap.to(".concept-process-cloud", { xPercent: 28, ease: "none", scrollTrigger: { trigger: ".concept-process", start: "top bottom", end: "bottom top", scrub: .8 } });
    });
    media.add("(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)", () => {
      const hero = rootRef.current!.querySelector<HTMLElement>(".concept-hero")!;
      const pan = gsap.quickTo(".folio-pan", "x", { duration: 1.15, ease: "power3.out" });
      const tilt = gsap.quickTo(".folio-pan", "y", { duration: 1.15, ease: "power3.out" });
      let frame = 0;
      const move = (event: PointerEvent) => {
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(() => {
          const bounds = hero.getBoundingClientRect();
          pan(26 * ((event.clientX - bounds.left) / bounds.width - .5));
          tilt(18 * ((event.clientY - bounds.top) / bounds.height - .5));
        });
      };
      const reset = () => { cancelAnimationFrame(frame); pan(0); tilt(0); };
      hero.addEventListener("pointermove", move);
      hero.addEventListener("pointerleave", reset);
      return () => {
        cancelAnimationFrame(frame);
        hero.removeEventListener("pointermove", move);
        hero.removeEventListener("pointerleave", reset);
      };
    });
    media.add("(min-width: 900px) and (prefers-reduced-motion: no-preference)", () => {
      const clip = clipRef.current;
      const track = trackRef.current;
      if (!clip || !track || !processRef.current) return;
      const tween = gsap.to(track, {
        x: () => -(track.scrollWidth - clip.clientWidth), ease: "none",
        scrollTrigger: {
          trigger: processRef.current, start: "top top", end: () => "+=" + Math.round(clip.clientWidth * 1.8),
          pin: true, refreshPriority: 1, scrub: .5, invalidateOnRefresh: true,
          onUpdate: (self) => setActiveStep(Math.round(self.progress * (STEPS.length - 1))),
        },
      });
      // Drive the engraving with the horizontal track, including reverse scrubs.
      gsap.utils.toArray<HTMLElement>(".concept-step", track).forEach((step) => {
        gsap.fromTo(step.querySelector(".concept-step-number"), { rotation: -9, yPercent: 16 }, {
          rotation: 9, yPercent: -8, ease: "none",
          scrollTrigger: { trigger: step, containerAnimation: tween, start: "left right", end: "right left", scrub: true },
        });
      });
      processTriggerRef.current = tween.scrollTrigger ?? null;
      return () => { processTriggerRef.current = null; };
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
    const target = document.getElementById(id === "concept-opening" ? "opening-stage" : id);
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
        <div id="opening-stage">
        <section className="concept-hero" aria-labelledby="concept-opening">
          <div className="folio-camera" aria-hidden="true">
            <div className="folio-pan">
              <img src={ART + "oxford.webp"} width="1672" height="940" alt="" fetchPriority="high" />
            </div>
          </div>
          <div className="concept-hero-copy">
            <h1 id="concept-opening" tabIndex={-1}><b><span>A clearer view</span></b><b><span>of the <em>evidence.</em></span></b></h1>
            <p>Explore scientific papers and trace each finding to the passage that supports it.</p>
            <div className="concept-hero-actions"><a data-magnetic className="concept-button concept-hero-cta" href="#concept-sample-heading" onClick={(event) => { event.preventDefault(); jumpTo("concept-sample-heading"); }}>Follow a claim <ArrowDown size={16} aria-hidden="true" /></a><Link to="/auth/sign-in" className="concept-button concept-secondary-cta" data-control onPointerEnter={prefetchSignIn} onFocus={prefetchSignIn} onPointerDown={prefetchSignIn}>Sign in <ArrowUpRight size={16} aria-hidden="true" /></Link></div>
          </div>
          <a className="concept-scroll-cue" href="#concept-overview-heading" onClick={(event) => { event.preventDefault(); jumpTo("concept-overview-heading"); }}>How it works <ArrowDown size={15} aria-hidden="true" /></a>
        </section>

        </div>
        <section className="concept-overview" aria-labelledby="concept-overview-heading">
          <h2 id="concept-overview-heading" tabIndex={-1}>Good research connects<br />the finding to the source.</h2>
          <div className="plate-grid">
            {PLATES.map(([title, caption, to]) => (
              <Link className="plate-link" key={title} to={to} onClick={event => {
                if (to.startsWith("#") && !event.metaKey && !event.ctrlKey && !event.shiftKey) {
                  event.preventDefault();
                  jumpTo(to.slice(1));
                }
              }}>
                <div className="plate-frame">
                  <img src={ART + "plates.webp"} alt="" decoding="async" loading="lazy" width="2172" height="724" />
                </div>
                <div className="plate-caption">
                  <h3>{title}<ArrowUpRight size={22} aria-hidden="true" /></h3>
                  <p>{caption}</p>
                </div>
              </Link>
            ))}
          </div>
        </section>

        <QuestionDeck />

        <section className="concept-sample" aria-labelledby="concept-sample-heading">
          <div className="concept-section-heading"><p>Static example</p><h2 id="concept-sample-heading" tabIndex={-1}>One claim.<br />A source you can open.</h2></div>
          <div className="concept-specimen">
            <p className="concept-question">How does KV-cache paging affect LLM serving throughput?</p>
            <p className="concept-finding">Kwon et al. report that vLLM reduces KV-cache memory waste and achieves <mark>2–4× higher serving throughput</mark> than the evaluated baselines at comparable latency.</p>
            <details className="concept-source" onToggle={() => { window.clearTimeout(refreshTimerRef.current); refreshTimerRef.current = window.setTimeout(() => ScrollTrigger.refresh(), 400); }}>
              <summary><span>Kwon et al., SOSP 2023</span><span className="concept-source-action">Read source <ChevronDown size={17} aria-hidden="true" /></span></summary>
              <div role="region" aria-label="Supporting passage" className="concept-source-content">
                <p>Supporting passage · Abstract</p>
                <blockquote>“vLLM improves the throughput of popular LLMs by 2–4× with the same level of latency”</blockquote>
                <a href="https://arxiv.org/abs/2309.06180" target="_blank" rel="noopener noreferrer">Read the original paper <ArrowUpRight size={15} aria-hidden="true" /></a>
              </div>
            </details>
            <p className="concept-scope">This summary draws on the paper’s abstract. Gains depend on the model, hardware and workload. EvidenceLedger has not independently reproduced the measurements.</p>
          </div>
        </section>

        <Observatory />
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
          <div className="archive-window" aria-hidden="true">
            <img className="archive-art" src={ART + "archive.webp"} alt="" loading="lazy" width="1672" height="940" />
          </div>
          <div className="concept-invitation-glass"><h2 id="concept-invitation-heading">What will you<br /><em>investigate?</em></h2><p>Keep your questions, papers and findings together in one research workspace.</p><Link data-magnetic className="concept-button" to="/auth/sign-up" onPointerEnter={prefetchSignUp} onFocus={prefetchSignUp} onPointerDown={prefetchSignUp}>Start your research <ArrowUpRight size={16} aria-hidden="true" /></Link></div>
        </section>
      </main>
      <footer className="concept-footer"><Link className="concept-brand" to="/"><BrandMark /><span>EvidenceLedger</span></Link><p>Research, in context.</p><div><a href="#concept-sample-heading" onClick={(event) => { event.preventDefault(); jumpTo("concept-sample-heading"); }}>Read the sample</a><Link to="/auth/sign-in">Sign in</Link><Link to="/methodology">Methodology</Link></div></footer>
    </div>
  );
}
