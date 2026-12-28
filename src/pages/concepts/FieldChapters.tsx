import { useState } from "react";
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
  return <section className="field-deck" aria-labelledby="field-title">
    <div className="specimens" aria-hidden="true">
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
        {questions.map(([name], i) => <button key={name} aria-pressed={active === i} onClick={() => select(i)}>{name}</button>)}
      </div>
      <div aria-live="polite"><p key={active} className="field-answer">{questions[active][1]}</p></div>
      <Link className="concept-button" to="/app?draft=prepared" onClick={event => {
        try { sessionStorage.setItem("evidenceledger:prepared-question", questions[active][1]); }
        catch { event.preventDefault(); setFailed(true); }
      }}>Open draft <ArrowUpRight aria-hidden="true" size={17} /></Link>
      {failed && <p role="alert">Copy the question above and paste it into your workspace.</p>}
    </div>
  </section>;
}
