import "./Landing.css";
import ProductDemo from "./ProductDemo";

const STEPS = [
  ["Upload a recording", "Audio or video of a customer interview, in English or Hinglish."],
  ["Get the insights", "Pain points, feature requests, bugs and praise, with duplicates merged."],
  ["Check the source", "Every insight links to the sentence it came from, so you can verify it."],
];

export default function Landing() {
  return (
    <div className="site">
      <nav>
        <a className="landing-brand" href="#">
          <img src="/insightpulse-logo.png" alt="InsightPulse" />
        </a>
      </nav>

      <section className="hero">
        <p className="hero-kicker"><span /> THE CUSTOMER VOICE, IN FOCUS</p>
        <h1>Hear what your customers actually said.</h1>
        <p>InsightPulse turns interview recordings into a clear list of what to fix and what to keep.</p>
        <a className="cta" href="#dashboard">Analyse a recording <span aria-hidden="true">↗</span></a>
      </section>

      <ProductDemo />

      <section className="steps">
        {STEPS.map(([title, body], index) => (
          <div key={title}>
            <span className="step-number" aria-hidden="true">{String(index + 1).padStart(2, "0")}</span>
            <h2>{title}</h2>
            <p>{body}</p>
          </div>
        ))}
      </section>

      <footer>
        Analysis runs on a local model. Hinglish audio is sent to Sarvam for transcription
        and translated into English.
      </footer>
    </div>
  );
}
