import { useLayoutEffect, useRef, useState } from "react";
import { ArrowUpRight, ChevronDown, Provenance } from "@/components/icons";
import { FOLIO_CHAPTERS } from "@/data/chapters";
import { gsap, ScrollTrigger } from "@/motion/register";

/** Public paper summary: explicitly a paraphrase, never a fabricated quotation or live run. */
export function InteractiveProofSpecimen() {
  const [passageOpen, setPassageOpen] = useState(false);
  const surfaceRef = useRef<HTMLDivElement>(null);
  const passageRef = useRef<HTMLDivElement>(null);
  const citationRef = useRef<HTMLButtonElement>(null);

  useLayoutEffect(() => {
    const surface = surfaceRef.current;
    const passage = passageRef.current;
    if (!surface || !passage) return;
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const reduced = media.matches;
    const from = surface.getBoundingClientRect().height;
    gsap.killTweensOf(surface);
    gsap.killTweensOf(passage);
    passage.inert = !passageOpen;
    if (reduced) {
      gsap.set(surface, { height: passageOpen ? "auto" : 0 });
      gsap.set(passage, { opacity: 1, y: 0 });
      ScrollTrigger.refresh();
      return;
    }
    gsap.fromTo(surface, { height: from }, {
      height: passageOpen ? passage.scrollHeight : 0, duration: 0.32, ease: "power3.out",
      onComplete: () => { if (passageOpen) gsap.set(surface, { height: "auto" }); ScrollTrigger.refresh(); },
    });
    gsap.to(passage, { opacity: passageOpen ? 1 : 0, y: passageOpen ? 0 : -6, duration: 0.22, overwrite: true });
    const settle = () => {
      if (!media.matches) return;
      gsap.killTweensOf(surface); gsap.killTweensOf(passage);
      gsap.set(surface, { height: passageOpen ? "auto" : 0 });
      gsap.set(passage, { opacity: 1, y: 0 });
      ScrollTrigger.refresh();
    };
    media.addEventListener("change", settle);
    return () => { media.removeEventListener("change", settle); gsap.killTweensOf(surface); gsap.killTweensOf(passage); };
  }, [passageOpen]);

  return (
    <section id="proof-specimen" aria-labelledby="proof-specimen-heading"
      className="relative scroll-mt-24 border-t border-[#D9D7D0] bg-[#F5F3EE] py-14 text-[#171717] sm:py-24">
      <div className="folio-container max-w-[1120px]">
        <div className="mb-7 border-b border-[#D9D7D0] pb-6">
          <p className="font-mono text-[11px] tracking-[0.12em] text-[#555555] uppercase">
            {FOLIO_CHAPTERS.find((chapter) => chapter.id === "proof-specimen")?.number} · Static example
          </p>
          <h2 id="proof-specimen-heading" className="mt-2 max-w-2xl font-serif text-[clamp(1.75rem,3.2vw,2.6rem)] leading-[1.12] tracking-[-0.02em]">
            Follow the claim. Read the source.
          </h2>
        </div>
        <div className="max-w-[760px]">
          <p className="font-mono text-[11px] tracking-[0.1em] text-[#585858] uppercase">Research question</p>
          <p className="mt-2 font-serif text-xl leading-snug">How does KV-cache paging affect LLM serving throughput?</p>
          <div className="mt-6 rounded-xl border border-[#D9D7D0] bg-[#FCFBF8] p-5 sm:p-7">
            <p className="font-mono text-[11px] tracking-[0.1em] text-[#476153] uppercase">Reported finding</p>
            <p className="mt-2 font-sans text-[15px] leading-[1.7]">
              Kwon et al. report that vLLM reduces KV-cache memory waste and achieves 2–4× higher serving throughput than the evaluated baselines at comparable latency.
            </p>
            <button ref={citationRef} type="button" aria-expanded={passageOpen} aria-controls="specimen-passage-panel"
              onClick={() => setPassageOpen((open) => !open)}
              className="specimen-citation mt-3 inline-flex min-h-11 items-center gap-2 rounded-lg border border-[#ad9061]/40 bg-[#ad9061]/8 px-3 font-mono text-xs text-[#45413a] hover:bg-[#ad9061]/15">
              <Provenance className="h-4 w-4" aria-hidden="true" />
              Kwon et al., SOSP 2023
              <ChevronDown className={`h-4 w-4 transition-transform duration-200 ${passageOpen ? "rotate-180" : ""}`} aria-hidden="true" />
              <span className="sr-only"> — {passageOpen ? "Hide" : "Read"} source</span>
            </button>
            <div ref={surfaceRef} className="overflow-hidden" style={{ height: 0 }}>
              <div ref={passageRef} id="specimen-passage-panel" role="region" aria-label="Supporting source" aria-hidden={!passageOpen} className="pt-4">
                <div className="border-l-2 border-[#ad9061] bg-[#F5F3EE] p-4">
                  <p className="font-mono text-[10px] tracking-[0.08em] text-[#585858] uppercase">Supporting passage · Abstract</p>
                  <blockquote className="mt-2 font-serif text-lg leading-relaxed">“vLLM improves the throughput of popular LLMs by 2–4× with the same level of latency”</blockquote>
                  <p className="mt-3 font-sans text-xs leading-relaxed text-[#585858]">Efficient Memory Management for Large Language Model Serving with PagedAttention</p>
                  <a href="https://arxiv.org/abs/2309.06180" target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex min-h-11 items-center gap-1 font-sans text-xs underline underline-offset-4">
                    Read the original abstract <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </a>
                </div>
              </div>
            </div>
          </div>
          <div className="mt-6 border-t border-[#D9D7D0] pt-4">
            <p className="font-mono text-[11px] tracking-[0.1em] text-[#585858] uppercase">Scope &amp; limitations</p>
            <p className="mt-2 font-sans text-sm leading-relaxed text-[#585858]">Reported gains depend on model, hardware, request distribution and batching. The paper evaluates OPT and LLaMA models with ShareGPT and Alpaca traces. These results do not establish a universal speedup or a comparison with newer serving systems. The finding is a paraphrase; the supporting passage is an excerpt from the abstract. These measurements have not been independently reproduced here.</p>
          </div>
        </div>
      </div>
    </section>
  );
}
