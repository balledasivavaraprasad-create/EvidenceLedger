import { gsap, useGSAP } from "@/motion/register";
import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight } from "@/components/icons";
import "./field-chapters.css";

const conditions = [
  ["Workload", "If requests get longer, does the gain hold?", "Compare input and output lengths. A short chat response and a long document put different demands on memory."],
  ["Hardware", "What if the GPU changes?", "Check the accelerator, memory capacity and device count before attributing a change in speed to the software."],
  ["Latency", "How long did each user wait?", "Compare throughput at the same latency target. A server can finish more requests per second while taking longer to answer each one."],
];

export function Observatory() {
  const [active, select] = useState(0);
  return <section className="observatory" aria-labelledby="observatory-title">
    <div className="night-sky" aria-hidden="true">
      <img alt="" loading="lazy" decoding="async" src="/images/landscape-concept/observatory.webp" />
      <svg viewBox="0 0 500 500" fill="none" stroke="currentColor">
        <circle cx="250" cy="250" r="230" strokeDasharray="1 7" strokeWidth="4" />
        <ellipse cx="250" cy="250" rx="244" ry="180" transform="rotate(-35 250 250)" />
        <circle cx="250" cy="20" r="6" fill="currentColor" />
      </svg>
    </div>
    <div className="night-copy">
      <h2 id="observatory-title">Change one<br /><em>condition.</em></h2>
      <div className="field-choices" role="group" aria-label="Comparison condition">
        {conditions.map(([name], i) => <button key={name} aria-pressed={active === i} onClick={() => select(i)}>{name}</button>)}
      </div>
      <div aria-live="polite">
        <div className="field-answer" key={active}>
          <h3>{conditions[active][1]}</h3>
          <p>{conditions[active][2]}</p>
        </div>
      </div>
    </div>
  </section>;
}

const questions = [
  ["Oceans", "How does ocean acidification affect shell formation in juvenile molluscs?"],
  ["Plants", "How does the timing of spring rainfall affect flowering in annual wildflowers?"],
  ["Astronomy", "How does atmospheric dust affect the colour of the Moon during a total lunar eclipse?"],
];

export function QuestionDeck() {
  const [active, select] = useState(0);
  const [failed, setFailed] = useState(false);
  const deck = useRef<HTMLDivElement>(null);
  const activeRef = useRef(0);
  const shuffle = useRef<(index: number) => void>(() => {});
  useGSAP(() => {
    const media = gsap.matchMedia();
    media.add("(prefers-reduced-motion: no-preference)", () => {
      const leaves = Array.from(deck.current!.children);
      const prints = leaves.map(leaf => leaf.firstElementChild!);
      const pose = (offset: number) => ({
        xPercent: [0, 29, -27][offset], yPercent: [5, -7, -6][offset],
        rotation: [-3, 13, -15][offset], scale: 1,
      });
      const timeline = gsap.timeline();
      prints.forEach((print, i) => {
        gsap.set(print, { transform: "none" });
        gsap.set(print, pose((i - activeRef.current + 3) % 3));
        gsap.set(leaves[i], { zIndex: i === activeRef.current ? 3 : 1 });
      });
      shuffle.current = next => {
        // Interrupt from the current pose, preserving the outgoing card until the crossover.
        timeline.clear().pause(0);
        const side = (next - activeRef.current + 3) % 3 === 1 ? 1 : -1;
        timeline.to(prints[next], {
          xPercent: side * 44, yPercent: -18, rotation: side * 17,
          scale: 1.02, duration: .43, ease: "power2.inOut",
        }, 0);
        prints.forEach((print, i) => {
          const front = i === next;
          timeline.set(leaves[i], { zIndex: front ? 3 : 1 }, .4);
          timeline.to(print, {
            ...pose((i - next + 3) % 3), duration: front ? .85 : 1.14,
            ease: front ? "power3.out" : "power2.inOut",
          }, front ? .43 : 0);
        });
        timeline.restart();
      };
      return () => { shuffle.current = () => {}; };
    });
    return () => media.revert();
  }, { scope: deck });

  function choose(index: number) {
    if (activeRef.current === index) return;
    shuffle.current(index);
    activeRef.current = index;
    select(index);
  }
  return <section className="field-deck" aria-labelledby="field-title">
    <div ref={deck} className="specimens" aria-hidden="true">
      {questions.map(([name], i) => (
        <div key={name} className="specimen-leaf">
          <div className="specimen-print" data-position={(i - active + 3) % 3}>
            <img src="/images/landscape-concept/specimens.webp" loading="lazy" decoding="async" alt="" />
          </div>
        </div>
      ))}
    </div>
    <div className="deck-copy">
      <h2 id="field-title">Pick a <em>question.</em></h2>
      <div className="field-choices" role="group" aria-label="Question topic">
        {questions.map(([name], i) => <button key={name} aria-pressed={active === i} onClick={() => choose(i)}>{name}</button>)}
      </div>
      <div aria-live="polite"><p key={active} className="field-answer">{questions[active][1]}</p></div>
      <Link data-magnetic className="concept-button" to="/app?draft=prepared" onClick={event => {
        try { sessionStorage.setItem("evidenceledger:prepared-question", questions[active][1]); }
        catch { event.preventDefault(); setFailed(true); }
      }}>Open draft <ArrowUpRight aria-hidden="true" size={17} /></Link>
      {failed && <p role="alert">Copy the question above and paste it into your workspace.</p>}
    </div>
  </section>;
}
