import { ArrowDown, ArrowRight, ArrowUpRight, Menu, X } from "lucide-react";
import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useOptionalAuth } from "@/lib/auth/AuthContext";
import { LedgerMark } from "@/components/ui/LedgerMark";
import { gsap, useGSAP } from "@/motion/register";
import { ComparabilitySection } from "@/sections/landing/ComparabilitySection";
import { MethodologySection } from "@/sections/landing/MethodologySection";

const NAV = [
  { id: "how-it-works", label: "How it works" },
  { id: "evidence", label: "Evidence" },
  { id: "comparability", label: "Comparisons" },
  { id: "methodology", label: "Methodology" },
];

const TRACE = [
  {
    label: "Claim",
    title: "A finding worth tracing",
    description: "Speculative decoding can accelerate autoregressive generation.",
    field: "Research claim",
    value: "Faster token generation",
    detail: "A paraphrased finding, linked to its source.",
  },
  {
    label: "Context",
    title: "The conditions behind it",
    description: "A speedup only makes sense alongside the model and serving setup.",
    field: "Experimental context",
    value: "Model · hardware · workload",
    detail: "Compare results only when their conditions align.",
  },
  {
    label: "Source",
    title: "Back to the paper",
    description: "Open the original research to examine the authors’ methods and results.",
    field: "Source reference",
    value: "Leviathan et al. · 2023",
    detail: "Fast Inference from Transformers via Speculative Decoding",
  },
] as const;

const STEPS = [
  {
    number: "01",
    title: "Ask a research question",
    text: "Describe the finding you need. Choose a quick search or a deeper review of the evidence.",
  },
  {
    number: "02",
    title: "Review the evidence",
    text: "Explore relevant papers and the passages behind the findings. See where evidence is limited or conflicting.",
  },
  {
    number: "03",
    title: "Compare in context",
    text: "Inspect reported measurements alongside their experimental conditions before drawing conclusions.",
  },
];

function LandingHeader() {
  const { status } = useOptionalAuth() ?? {};
  const [open, setOpen] = useState(false);
  return (
    <header className="folio-header">
      <div className="folio-header-inner">
        <a className="folio-brand" href="#top" aria-label="EvidenceLedger home">
          <LedgerMark className="folio-mark" />
          <span>EvidenceLedger</span>
        </a>
        <nav className="folio-desktop-nav" aria-label="Main navigation">
          {NAV.map((item) => <a key={item.id} href={`#${item.id}`}>{item.label}</a>)}
        </nav>
        <div className="folio-header-actions">
          {status !== "authenticated" && <Link className="folio-signin" to="/auth/sign-in">Sign in</Link>}
          <Link className="folio-header-cta" to={status === "authenticated" ? "/app" : "/auth/sign-up"}>
            {status === "authenticated" ? "Open workspace" : "Get started"} <ArrowUpRight size={16} aria-hidden="true" />
          </Link>
          <button type="button" className="folio-menu-toggle" aria-label={open ? "Close navigation" : "Open navigation"} aria-expanded={open} aria-controls="folio-mobile-nav" onClick={() => setOpen(!open)}>
            {open ? <X size={21} /> : <Menu size={21} />}
          </button>
        </div>
      </div>
      {open && <nav id="folio-mobile-nav" className="folio-mobile-nav" aria-label="Mobile navigation">
        {NAV.map((item) => <a key={item.id} href={`#${item.id}`} onClick={() => setOpen(false)}>{item.label}<ArrowUpRight size={16} /></a>)}
        {status !== "authenticated" && <Link to="/auth/sign-in" onClick={() => setOpen(false)}>Sign in <ArrowRight size={16} /></Link>}
      </nav>}
    </header>
  );
}

function EvidenceArtwork() {
  const [active, setActive] = useState(0);
  const trace = TRACE[active];
  const artRef = useRef<HTMLDivElement>(null);
  useGSAP(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    gsap.fromTo("[data-trace-content]", { y: 7, opacity: 0.55 }, { y: 0, opacity: 1, duration: 0.32, ease: "power2.out" });
    gsap.fromTo("[data-trace-line]", { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 0.55, ease: "power2.out" });
  }, { scope: artRef, dependencies: [active], revertOnUpdate: true });

  return (
    <div className="folio-art" ref={artRef}>
      <div className="art-grid" aria-hidden="true" />
      <svg className="art-contours" viewBox="0 0 600 520" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        {Array.from({ length: 15 }, (_, i) => <path key={i} d={`M ${-90 + i * 12} 520 C ${60 + i * 11} ${380 + i * 3}, ${40 + i * 14} ${90 + i * 7}, ${310 + i * 11} ${82 + i * 5} S ${510 + i * 10} ${250 + i * 8}, 700 ${110 + i * 13}`} />)}
      </svg>
      <div className="art-orbit art-orbit-one" aria-hidden="true" />
      <div className="art-orbit art-orbit-two" aria-hidden="true" />
      <div className="art-topline"><span>Evidence specimen</span><span>EL / 001</span></div>
      <div className="art-sheet-stack">
        <div className="art-sheet-back" aria-hidden="true" />
        <div className="art-sheet">
          <div className="sheet-top"><LedgerMark className="sheet-mark" /><span>Research record</span><span className="sheet-index">{String(active + 1).padStart(2, "0")} / 03</span></div>
          <div className="sheet-content" data-trace-content key={active}>
            <p className="sheet-label">{trace.field}</p>
            <h2>{trace.value}</h2>
            <p className="sheet-description">{trace.detail}</p>
          </div>
          <div className="sheet-diagram" aria-hidden="true">
            <svg viewBox="0 0 320 48" fill="none" preserveAspectRatio="none">
              <path d="M10 30H106L126 12H204L224 30H310" stroke="#bdc9c0" strokeWidth="1.5" />
              <path data-trace-line d={active === 0 ? "M10 30H106" : active === 1 ? "M106 30L126 12H204" : "M204 12L224 30H310"} pathLength="1" strokeDasharray="1" stroke="#a1491d" strokeWidth="2.5" />
              {[10, 106, 204, 310].map((x, i) => <circle key={x} cx={x} cy={i === 2 ? 12 : 30} r={i === [0, 2, 3][active] ? 4.5 : 3} fill={i === [0, 2, 3][active] ? "#a1491d" : "#81968a"} />)}
            </svg>
          </div>
        </div>
      </div>
      <div className="art-bottom">
        <div className="art-tabs" role="group" aria-label="Explore the evidence specimen">
          {TRACE.map((item, index) => <button key={item.label} type="button" aria-pressed={active === index} onClick={() => setActive(index)}>{item.label}</button>)}
        </div>
        <p aria-live="polite">{trace.title}</p>
      </div>
    </div>
  );
}

export function CinematicLandingPage() {
  const root = useRef<HTMLDivElement>(null);
  const { status } = useOptionalAuth() ?? {};

  useGSAP(() => {
    const media = gsap.matchMedia();
    media.add("(prefers-reduced-motion: no-preference)", () => {
      const intro = gsap.timeline({ defaults: { ease: "power3.out" } });
      intro.from("[data-hero-line]", { y: 18, opacity: 0.65, duration: 0.65, stagger: 0.09, clearProps: "transform,opacity" }, 0)
        .from(".folio-art", { y: 16, scale: 0.985, opacity: 0.7, duration: 0.8, clearProps: "transform,opacity" }, 0.08);
      const specimenTurn = gsap.timeline({
        scrollTrigger: { trigger: ".folio-hero", start: "top top", end: "bottom top", scrub: 0.55 },
      });
      specimenTurn.to(".specimen-object", { rotate: 35, yPercent: 14, scale: 1.13, ease: "none" }, 0)
        .to(".specimen-scale", { rotate: -24, ease: "none" }, 0);
      gsap.fromTo(".process-rule", { scaleX: 0 }, {
        scaleX: 1, ease: "none",
        scrollTrigger: { trigger: ".folio-step-list", start: "top 90%", end: "bottom 48%", scrub: true },
      });
      gsap.utils.toArray<HTMLElement>("[data-story-step]").forEach((el) => {
        gsap.from(el, {
          y: 18, opacity: 0.7, duration: 0.65, ease: "power2.out",
          scrollTrigger: { trigger: el, start: "top 92%", once: true },
        });
      });
      gsap.to(".folio-scroll-progress", {
        scaleX: 1, transformOrigin: "left center", ease: "none",
        scrollTrigger: { trigger: root.current, start: "top top", end: "bottom bottom", scrub: true },
      });
    });
    media.add("(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)", () => {
      const stage = root.current?.querySelector<HTMLElement>(".specimen-stage");
      const tilt = stage?.querySelector<HTMLElement>(".specimen-tilt");
      if (!stage || !tilt) return;
      const pitch = gsap.quickTo(tilt, "rotationX", { duration: 0.65, ease: "power3.out" });
      const yaw = gsap.quickTo(tilt, "rotationY", { duration: 0.65, ease: "power3.out" });
      const track = (event: PointerEvent) => {
        const bounds = stage.getBoundingClientRect();
        pitch((0.5 - (event.clientY - bounds.top) / bounds.height) * 18);
        yaw(((event.clientX - bounds.left) / bounds.width - 0.5) * 22);
      };
      const settle = () => { pitch(0); yaw(0); };
      stage.addEventListener("pointermove", track);
      stage.addEventListener("pointerleave", settle);
      return () => {
        stage.removeEventListener("pointermove", track);
        stage.removeEventListener("pointerleave", settle);
      };
    });
    return () => media.revert();
  }, { scope: root });

  return (
    <div className="folio-site" ref={root} id="top">
      <a href="#main-content" className="skip-link visually-hidden">Skip to content</a>
      <LandingHeader />
      <div className="folio-scroll-progress" aria-hidden="true" />
      <main id="main-content">
        <section className="folio-hero">
          <div className="folio-hero-copy">
            <p className="folio-kicker" data-hero-line><span className="folio-kicker-line" /> Scientific literature &amp; evidence</p>
            <h1 data-hero-line>Follow the evidence.<br /><em>Find the answer.</em></h1>
            <p className="folio-hero-description" data-hero-line>Explore scientific literature, trace findings to their sources, and compare results in context.</p>
            <div className="folio-hero-actions" data-hero-line>
              <Link className="folio-primary" to={status === "authenticated" ? "/app" : "/auth/sign-up"}>
                {status === "authenticated" ? "Open workspace" : "Start researching"} <ArrowUpRight size={18} aria-hidden="true" />
              </Link>
              <a className="folio-text-link" href="#how-it-works">See how it works <ArrowDown size={16} aria-hidden="true" /></a>
            </div>
            <p className="folio-access-note">Portfolio staging · Access is limited to approved researchers.</p>
          </div>
          <div className="specimen-stage" aria-hidden="true">
            <div className="specimen-scale" />
            <div className="specimen-tilt"><img className="specimen-object" src="/images/folio-sculpture.webp" alt="" width="1024" height="1024" fetchPriority="high" /></div>
          </div>
        </section>

        <section className="folio-process" id="how-it-works" aria-labelledby="process-heading">
          <div className="folio-section-heading" data-story-step>
            <p className="folio-kicker"><span className="folio-kicker-line" /> The research process</p>
            <h2 id="process-heading">From question to <em>source.</em></h2>
            <p>Follow a transparent path from a research question to the evidence behind each finding.</p>
          </div>
          <div className="folio-step-list">
            <span className="process-rule" aria-hidden="true" />
            {STEPS.map((step) => <article key={step.number} className="folio-step" data-story-step>
              <span className="step-number">{step.number}</span>
              <h3>{step.title}</h3>
              <p>{step.text}</p>
            </article>)}
          </div>
        </section>

        <section className="folio-evidence" id="evidence" aria-labelledby="evidence-heading">
          <div className="folio-evidence-inner">
            <div data-story-step>
              <p className="folio-kicker"><span className="folio-kicker-line" /> Source transparency</p>
              <h2 id="evidence-heading">Every claim has a <em>context.</em></h2>
              <p>Read the passage, inspect the measurement, and see the conditions that shape the result. EvidenceLedger keeps limitations visible throughout.</p>
              <a className="folio-text-link" href="#comparability">Explore an example comparison <ArrowRight size={17} aria-hidden="true" /></a>
            </div>
            <div className="source-exhibit"><EvidenceArtwork />
            <div className="evidence-reference" data-story-step>
              <span className="reference-caption">Example source</span>
              <h3>Fast Inference from Transformers via Speculative Decoding</h3>
              <p>Leviathan, Kalman &amp; Matias · 2023</p>
              <a href="https://arxiv.org/abs/2211.17192" target="_blank" rel="noreferrer">Read the paper <ArrowUpRight size={16} aria-hidden="true" /></a>
              <span className="reference-rule" aria-hidden="true" />
            </div>
            </div>
          </div>
        </section>
        <ComparabilitySection />
        <MethodologySection />
        <section className="folio-closing">
          <p className="folio-kicker"><span className="folio-kicker-line" /> Research workspace</p>
          <h2>Make your next question <em>count.</em></h2>
          <p>Bring your research question to EvidenceLedger.</p>
          <Link className="folio-primary" to={status === "authenticated" ? "/app" : "/auth/sign-up"}>
            {status === "authenticated" ? "Open workspace" : "Create an account"} <ArrowUpRight size={18} aria-hidden="true" />
          </Link>
        </section>
      </main>
      <footer className="folio-footer"><span>EvidenceLedger</span><span>Research, grounded in evidence.</span><a href="#top">Back to top ↑</a></footer>
    </div>
  );
}
