import { useState } from "react";
import { ArrowUpRight, BookOpen, CheckCircle2, Info } from "lucide-react";

/**
 * Scene 04 — Interactive Claim-to-Passage Proof Specimen.
 * Static, publicly sourced demonstration (Kwon et al., SOSP 2023, arXiv:2309.06180)
 * clearly distinguished from live authenticated synthesis runs.
 */
export function InteractiveProofSpecimen() {
  const [passageOpen, setPassageOpen] = useState(true);

  return (
    <section
      id="proof-specimen"
      aria-labelledby="proof-specimen-heading"
      className="relative border-t border-[#D9D7D0] bg-[#F5F3EE] py-20 text-[#151719] sm:py-24"
    >
      <div className="folio-container max-w-[1120px]">
        <div className="mb-10 flex flex-wrap items-end justify-between gap-4 border-b border-[#D9D7D0] pb-6">
          <div>
            <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#3457A5] uppercase">
              Interactive Proof Specimen · Static Archive Excerpt
            </p>
            <h2
              id="proof-specimen-heading"
              className="mt-2 font-serif text-[clamp(1.75rem,3.2vw,2.6rem)] leading-[1.12] font-normal tracking-[-0.02em] text-[#151719]"
            >
              Trace a claim to its supporting passage.
            </h2>
          </div>
          <span className="inline-flex items-center gap-2 rounded-full border border-[#D9D7D0] bg-[#FCFBF8] px-3 py-1 font-mono text-[11px] text-[#535960]">
            <Info className="h-3.5 w-3.5 text-[#A88B5C]" aria-hidden="true" />
            Public static specimen · Not a live query
          </span>
        </div>

        <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start">
          {/* Left column: Question + Finding + Interactive Citation */}
          <div className="space-y-6 lg:col-span-6">
            <div>
              <p className="font-mono text-[11px] tracking-[0.1em] text-[#535960] uppercase">
                Research Question
              </p>
              <p className="mt-1.5 font-serif text-xl leading-snug text-[#151719]">
                How does virtualized KV-cache paging affect LLM serving throughput under memory-bound
                batching?
              </p>
            </div>

            <div className="rounded-xl border border-[#D9D7D0] bg-[#FCFBF8] p-6">
              <p className="font-mono text-[11px] tracking-[0.1em] text-[#28745B] uppercase">
                Reported Finding
              </p>
              <p className="mt-2 font-sans text-[15px] leading-[1.7] text-[#151719]">
                Replacing contiguous KV-cache pre-allocation with block-level paging reduces internal
                fragmentation to under 4% of KV memory and enables 2–4x higher serving throughput
                than prior contiguous systems at equivalent latency{" "}
                <button
                  type="button"
                  aria-expanded={passageOpen}
                  aria-controls="specimen-passage-panel"
                  onClick={() => setPassageOpen((prev) => !prev)}
                  className={`inline-flex items-center gap-1 rounded px-2 py-0.5 font-mono text-xs font-medium transition-colors ${
                    passageOpen
                      ? "bg-[#3457A5] text-[#FCFBF8]"
                      : "border border-[#3457A5]/40 bg-[#3457A5]/8 text-[#3457A5] hover:bg-[#3457A5]/15"
                  }`}
                >
                  [Kwon et al., SOSP 2023]
                </button>
                .
              </p>
              <p className="mt-3 font-sans text-xs text-[#535960]">
                Select the citation badge to toggle the verified source passage.
              </p>
            </div>

            <div className="border-t border-[#D9D7D0] pt-4">
              <p className="font-mono text-[11px] tracking-[0.1em] text-[#535960] uppercase">
                Scope &amp; Limitations
              </p>
              <p className="mt-1.5 font-sans text-xs leading-relaxed text-[#535960]">
                Measured on OPT-13B, LLaMA-7B, and LLaMA-13B with ShareGPT/Alpaca request traces on
                NVIDIA A100 GPUs. Gains depend on prompt-length variance and batch-size headroom;
                results are not directly comparable across FP8/speculative decoding setups without
                matching hardware and workload conditions.
              </p>
            </div>
          </div>

          {/* Right column: Supporting Passage & Provenance */}
          <div
            id="specimen-passage-panel"
            className={`transition-all duration-200 ease-out lg:col-span-6 ${
              passageOpen ? "opacity-100 translate-y-0" : "opacity-60 translate-y-1"
            }`}
          >
            <div className="rounded-xl border border-[#D9D7D0] bg-[#FCFBF8] p-6 shadow-[0_8px_24px_-12px_rgba(21,23,25,0.08)]">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#ECEAE4] pb-3">
                <span className="inline-flex items-center gap-2 font-mono text-[11px] font-medium text-[#28745B] uppercase">
                  <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                  Supporting Passage · Section 1 &amp; 6
                </span>
                <span className="font-mono text-[11px] text-[#535960]">arXiv:2309.06180</span>
              </div>

              {passageOpen ? (
                <div className="mt-4 space-y-4">
                  <blockquote className="border-l-2 border-[#3457A5] bg-[#F5F3EE] px-4 py-3 font-serif text-[15px] leading-relaxed text-[#151719]">
                    “PagedAttention achieves near-zero waste in KV cache memory (under 4%) and
                    improves the throughput of popular LLMs by 2–4x with the same level of latency
                    compared to the state-of-the-art systems, such as FasterTransformer and Orca.”
                  </blockquote>

                  <dl className="grid grid-cols-1 gap-3 border-t border-[#ECEAE4] pt-4 font-mono text-xs sm:grid-cols-2">
                    <div>
                      <dt className="text-[10px] tracking-[0.08em] text-[#535960] uppercase">
                        Source Paper
                      </dt>
                      <dd className="mt-0.5 font-sans font-medium text-[#151719]">
                        Efficient Memory Management for Large Language Model Serving with
                        PagedAttention
                      </dd>
                    </div>
                    <div>
                      <dt className="text-[10px] tracking-[0.08em] text-[#535960] uppercase">
                        Matched Conditions
                      </dt>
                      <dd className="mt-0.5 text-[#151719]">
                        A100 GPU · ShareGPT / Alpaca · LLaMA-7B/13B, OPT-13B
                      </dd>
                    </div>
                  </dl>

                  <div className="flex items-center justify-between border-t border-[#ECEAE4] pt-3">
                    <span className="inline-flex items-center gap-1.5 font-sans text-xs text-[#535960]">
                      <BookOpen className="h-3.5 w-3.5 text-[#3457A5]" aria-hidden="true" />
                      ACM SOSP ’23
                    </span>
                    <a
                      href="https://arxiv.org/abs/2309.06180"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 font-mono text-xs font-medium text-[#3457A5] hover:underline"
                    >
                      Inspect arXiv source
                      <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </a>
                  </div>
                </div>
              ) : (
                <p className="mt-4 font-sans text-sm text-[#535960]">
                  Passage collapsed. Select{" "}
                  <span className="font-mono text-xs text-[#3457A5]">[Kwon et al., SOSP 2023]</span>{" "}
                  to inspect the exact excerpt and conditions.
                </p>
              )}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
