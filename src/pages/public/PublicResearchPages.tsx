import { useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, ArrowUpRight } from "@/components/icons";
import { BrandMark } from "@/components/ui/BrandMark";
import { QuestionWorkshop, ReviewSignals } from "@/components/public/ResearchTools";
import { gsap, useGSAP } from "@/motion/register";
import "./public-research.css";

function PublicResearchPage({ guide }: { guide: boolean }) {
  const root = useRef<HTMLDivElement>(null);
  const title = guide ? "Ask a question worth following." : "Know what a check actually means.";
  useEffect(() => { const old = document.title; document.title = (guide ? "Research guide" : "Methodology") + " — EvidenceLedger"; return () => { document.title = old; }; }, [guide]);
  useGSAP(() => {
    const media = gsap.matchMedia();
    media.add("(prefers-reduced-motion: no-preference)", () => {
      gsap.from(".public-research-intro", { opacity: 0, y: 18, duration: .7, ease: "folioEditorial" });
      gsap.from(".public-research-surface", { opacity: 0, y: 20, scale: .985, duration: .72, ease: "folioEditorial" });
    });
    return () => media.revert();
  }, { scope: root });
  return <div className="public-research-page" ref={root}>
    <a className="skip-link visually-hidden" href="#public-research-main">Skip to content</a>
    <header><Link to="/" className="concept-brand"><BrandMark /><span>EvidenceLedger</span></Link><nav aria-label="Research resources"><Link to="/research-guide" aria-current={guide ? "page" : undefined}>Research guide</Link><Link to="/methodology" aria-current={!guide ? "page" : undefined}>Methodology</Link><Link to="/auth/sign-in">Sign in</Link></nav></header>
    <main id="public-research-main"><div className="public-research-intro"><Link to="/" className="public-back"><ArrowLeft size={15} aria-hidden="true" /> Back to EvidenceLedger</Link><p>{guide ? "Research guide" : "Methodology"}</p><h1>{title}</h1><p>{guide ? "Make the question specific enough to investigate, and keep the conditions that matter in view." : "Source traceability, structural checks and human review answer different questions. Keep their boundaries visible."}</p></div>
      <section className="public-research-surface" aria-label={guide ? "Prepare a research question" : "Understand review signals"}>{guide ? <QuestionWorkshop /> : <ReviewSignals />}</section>
      <section className="public-research-notes" aria-labelledby="public-notes-heading"><h2 id="public-notes-heading">{guide ? "Before you run the research." : "A transparent result includes its limits."}</h2><div>{(guide ? [
        ["Name the outcome.", "Ask about a measurable outcome such as throughput, latency or memory. Avoid combining unrelated questions in one run."],
        ["Keep the conditions.", "Add the model, hardware and workload when they matter. Unknown conditions should stay unknown until the source discloses them."],
        ["Read beyond the answer.", "Inspect attached passages, source locations and limitations. The current workspace focuses on LLM inference efficiency."],
      ] : [
        ["Missing is a meaningful state.", "An undisclosed field is not a measured value. EvidenceLedger should not fill a missing experimental condition by inference."],
        ["A citation is a route to context.", "Available full text, abstract excerpts and source coordinates offer different levels of inspection. Read what is actually attached."],
        ["Reproduction is a separate claim.", "A structural check, excerpt match or recorded review does not establish that the experiment was independently rerun."],
      ]).map(([heading, text]) => <article key={heading}><h3>{heading}</h3><p>{text}</p></article>)}</div></section>
    </main><footer><p>EvidenceLedger. Research, in context.</p><Link to={guide ? "/methodology" : "/research-guide"}>{guide ? "Read the methodology" : "Prepare a research question"}<ArrowUpRight size={16} aria-hidden="true" /></Link></footer>
  </div>;
}
export function MethodologyPage() { return <PublicResearchPage guide={false} />; }
export function ResearchGuidePage() { return <PublicResearchPage guide />; }
