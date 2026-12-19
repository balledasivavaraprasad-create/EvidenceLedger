import { useLayoutEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, Check, Copy, FileCheck2, Quote, UserCheck } from "@/components/icons";
import { SelectionGroup } from "@/components/ui/SelectionGroup";
import { gsap, ScrollTrigger } from "@/motion/register";

const SIGNALS = [
  { key: "structure", title: "Schema check", icon: FileCheck2, heading: "A well-formed record is a starting point.", text: "A schema check confirms that a record has the expected fields and types. It does not establish that a scientific finding is correct.", detail: "Read the disclosed fields. Treat missing conditions as unknown." },
  { key: "passage", title: "Excerpt match", icon: Quote, heading: "Find the words. Then read around them.", text: "A matching excerpt locates the quotation in the available source text. Context, qualifications and experimental setup still matter.", detail: "An excerpt match is not an independent reproduction of a result." },
  { key: "review", title: "Curator review", icon: UserCheck, heading: "Human review is a distinct recorded step.", text: "Where a curator review is recorded, it remains separate from automated checks. Read the actual review status and available history.", detail: "A review label does not imply that an experiment was rerun." },
];

export function ReviewSignals() {
  const [value, setValue] = useState("structure");
  const panel = useRef<HTMLDivElement>(null);
  const active = SIGNALS.find((signal) => signal.key === value)!;
  const Icon = active.icon;
  useLayoutEffect(() => {
    if (!panel.current) return;
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (media.matches) { ScrollTrigger.refresh(); return; }
    const tween = gsap.fromTo(panel.current, { opacity: .3, y: 12, scale: .985 }, { opacity: 1, y: 0, scale: 1, duration: .34, ease: "folioEditorial", clearProps: "transform,opacity", onComplete: () => ScrollTrigger.refresh() });
    const settle = () => { if (media.matches) { tween.progress(1); tween.kill(); } };
    media.addEventListener("change", settle);
    return () => { media.removeEventListener("change", settle); tween.kill(); };
  }, [value]);
  return <div className="review-signals">
    <SelectionGroup value={value} aria-label="Review signal explanations" className="review-signal-controls">{SIGNALS.map((signal) => <button key={signal.key} type="button" aria-pressed={value === signal.key} onClick={() => setValue(signal.key)}>{signal.title}</button>)}</SelectionGroup>
    <div className="review-glass-stack"><span aria-hidden="true" className="review-glass-back" /><div ref={panel} className="review-glass-front" data-material aria-live="polite"><Icon size={27} aria-hidden="true" /><p className="review-signal-label">What this signal means</p><h3>{active.heading}</h3><p>{active.text}</p><div className="review-signal-boundary">{active.detail}</div></div></div>
  </div>;
}

const QUESTIONS = [
  { label: "Serving", question: "How does KV-cache paging affect LLM serving throughput?" },
  { label: "Memory", question: "What memory savings does KV-cache quantization report, and under which conditions?" },
  { label: "Comparison", question: "Which serving results can be compared under matching hardware and workload conditions?" },
];

export function QuestionWorkshop() {
  const [template, setTemplate] = useState("Serving");
  const [question, setQuestion] = useState(QUESTIONS[0].question);
  const [model, setModel] = useState("");
  const [hardware, setHardware] = useState("");
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");
  const draft = [question.trim(), model.trim() && "Model: " + model.trim(), hardware.trim() && "Hardware: " + hardware.trim()].filter(Boolean).join("\n").slice(0, 2000);
  const output = useRef<HTMLTextAreaElement>(null);
  const copy = async () => {
    try { await navigator.clipboard.writeText(draft); setCopied(true); setError(""); }
    catch { output.current?.focus(); output.current?.select(); setError("Select and copy the prepared question."); }
  };
  return <form className="question-workshop" onSubmit={(event) => event.preventDefault()} onChange={() => { setCopied(false); setError(""); }}>
    <SelectionGroup value={template} aria-label="Question starting points" className="review-signal-controls">{QUESTIONS.map((item) => <button type="button" key={item.label} aria-pressed={template === item.label} onClick={() => { setTemplate(item.label); setQuestion(item.question); setCopied(false); }}>{item.label}</button>)}</SelectionGroup>
    <label htmlFor="public-research-question">Your question</label><textarea id="public-research-question" value={question} maxLength={1600} onChange={(event) => setQuestion(event.target.value)} rows={3} />
    <div className="question-conditions"><div><label htmlFor="public-research-model">Model <span>optional</span></label><input id="public-research-model" value={model} onChange={(event) => setModel(event.target.value)} placeholder="For example, LLaMA-13B" maxLength={120} /></div><div><label htmlFor="public-research-hardware">Hardware <span>optional</span></label><input id="public-research-hardware" value={hardware} onChange={(event) => setHardware(event.target.value)} placeholder="For example, A100" maxLength={120} /></div></div>
    <label htmlFor="public-prepared-question" className="sr-only">Prepared question</label><textarea className="prepared-question" id="public-prepared-question" ref={output} value={draft} readOnly rows={3} />
    <div className="question-workshop-actions"><button type="button" onClick={copy}>{copied ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}{copied ? "Copied" : "Copy question"}</button><Link className="public-primary-link" to="/app?draft=prepared" onClick={(event) => { if (question.trim().length < 5) { event.preventDefault(); setError("Write a question of at least five characters."); return; } try { sessionStorage.setItem("evidenceledger:prepared-question", draft); } catch { event.preventDefault(); setError("Copy your prepared question, then open the workspace."); } }}>Continue in workspace <ArrowUpRight size={16} aria-hidden="true" /></Link></div>
    {error && <p role="alert" className="question-workshop-error">{error}</p>}
  </form>;
}
