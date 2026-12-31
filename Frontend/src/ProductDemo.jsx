import { useEffect, useRef, useState } from "react";
import "./ProductDemo.css";

const SCENES = [
  { id: "signal", label: "THE CUSTOMER VOICE", duration: 5000 },
  { id: "upload", label: "ONE RECORDING", duration: 5000 },
  { id: "analysis", label: "LISTENING FOR SIGNAL", duration: 7000 },
  { id: "insights", label: "PATTERNS, MADE CLEAR", duration: 8000 },
  { id: "action", label: "READY FOR WHAT'S NEXT", duration: 5000 },
];

const TOTAL_DURATION = SCENES.reduce((total, scene) => total + scene.duration, 0);
const SAMPLE_INSIGHTS = [
  { label: "Pain point", color: "rose", text: "Getting started takes too many steps." },
  { label: "Feature request", color: "gold", text: "Show progress in one clear place." },
  { label: "Positive", color: "teal", text: "Support made the experience feel easy." },
];

function formatTime(milliseconds) {
  const seconds = Math.floor(milliseconds / 1000);
  return `0:${String(seconds).padStart(2, "0")}`;
}

function getSceneIndex(elapsed) {
  let boundary = 0;
  for (let index = 0; index < SCENES.length; index += 1) {
    boundary += SCENES[index].duration;
    if (elapsed < boundary) return index;
  }
  return SCENES.length - 1;
}

function SceneVisual({ scene }) {
  if (scene === "signal") {
    return (
      <div className="demo-visual demo-visual-signal">
        <div className="demo-audio-label"><span /> CUSTOMER INTERVIEW · 23:18</div>
        <div className="demo-waveform" aria-hidden="true">
          {[34, 58, 42, 76, 51, 88, 47, 66, 38, 72, 49, 92, 56, 73, 42, 64, 35, 81, 50, 68, 41, 75, 54, 89, 44, 63, 36, 71].map((height, index) => (
            <i key={index} style={{ "--wave-height": `${height}%`, "--wave-delay": `${index * -35}ms` }} />
          ))}
        </div>
        <p className="demo-quote">“I like the product, but getting started takes too long.”</p>
        <span className="demo-quote-source">A moment worth understanding</span>
      </div>
    );
  }

  if (scene === "upload") {
    return (
      <div className="demo-visual demo-visual-upload">
        <div className="demo-file-icon" aria-hidden="true">♫</div>
        <div className="demo-file-copy">
          <strong>Customer interview.mp3</strong>
          <span>Audio · 23 minutes · English</span>
        </div>
        <span className="demo-file-ready">READY</span>
        <div className="demo-upload-rule"><span /></div>
        <p>One conversation. A clearer view of what matters.</p>
      </div>
    );
  }

  if (scene === "analysis") {
    return (
      <div className="demo-visual demo-visual-analysis">
        <span className="demo-spinner" aria-hidden="true" />
        <p className="demo-analysis-kicker">ANALYSIS IN PROGRESS</p>
        <h3>Listening for customer insights</h3>
        <p className="demo-analysis-caption">Finding recurring themes and the moments behind them.</p>
        <div className="demo-analysis-track" aria-hidden="true"><span /></div>
        <div className="demo-analysis-steps">
          <span className="is-complete">Transcribe</span>
          <span className="is-active">Find themes</span>
          <span>Connect evidence</span>
        </div>
      </div>
    );
  }

  if (scene === "insights") {
    return (
      <div className="demo-visual demo-visual-insights">
        <div className="demo-insights-head">
          <span>INTERVIEW INSIGHTS</span>
          <strong>03 findings</strong>
        </div>
        {SAMPLE_INSIGHTS.map((insight, index) => (
          <article
            className={`demo-insight-card demo-insight-${insight.color}`}
            key={insight.label}
            style={{ "--card-delay": `${index * 180}ms` }}
          >
            <div><i />{insight.label}</div>
            <p>{insight.text}</p>
          </article>
        ))}
      </div>
    );
  }

  return (
    <div className="demo-visual demo-visual-action">
      <div className="demo-recommendation-label"><span>✳</span> AI SUGGESTION · THIS INTERVIEW</div>
      <h3>Make the first session feel effortless.</h3>
      <p>Prioritize a guided setup flow, then check whether new customers reach value sooner.</p>
      <div className="demo-evidence">
        <span>CONNECTED TO CUSTOMER EVIDENCE</span>
        <blockquote>“I wasn’t sure what to do after I signed in.”</blockquote>
        <small>Interview moment · 04:32</small>
      </div>
    </div>
  );
}

function SceneCopy({ scene }) {
  const copy = {
    signal: {
      eyebrow: "CUSTOMER RESEARCH, MADE CLEAR",
      title: "Every conversation has a signal.",
      body: "InsightPulse helps teams hear what customers mean, not just what they said.",
    },
    upload: {
      eyebrow: "01 · START WITH A CONVERSATION",
      title: "Bring the real conversation.",
      body: "Drop in an interview recording. Keep the context, the nuance, and the customer voice.",
    },
    analysis: {
      eyebrow: "02 · ANALYZE THE INTERVIEW",
      title: "Let the themes come into focus.",
      body: "Related feedback is grouped into pain points, requests, bugs, and bright spots.",
    },
    insights: {
      eyebrow: "03 · SEE THE PATTERNS",
      title: "Know what customers need next.",
      body: "Clear findings make recurring friction and product opportunities easier to act on.",
    },
    action: {
      eyebrow: "04 · MOVE WITH CONFIDENCE",
      title: "Turn feedback into a next step.",
      body: "Explore a grounded suggestion, then trace it back to the customer evidence.",
    },
  }[scene];

  return (
    <div className="demo-scene-copy">
      <p className="demo-scene-eyebrow">{copy.eyebrow}</p>
      <h2>{copy.title}</h2>
      <p className="demo-scene-body">{copy.body}</p>
    </div>
  );
}

export default function ProductDemo() {
  const startTimeRef = useRef(Date.now());
  const [elapsed, setElapsed] = useState(0);
  const [playing, setPlaying] = useState(
    () => !window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );

  useEffect(() => {
    if (!playing) return undefined;
    const timer = window.setInterval(() => {
      const next = Math.min(Date.now() - startTimeRef.current, TOTAL_DURATION);
      setElapsed(next);
      if (next >= TOTAL_DURATION) setPlaying(false);
    }, 80);
    return () => window.clearInterval(timer);
  }, [playing]);

  const sceneIndex = getSceneIndex(elapsed);
  const scene = SCENES[sceneIndex];
  const progress = Math.min(100, (elapsed / TOTAL_DURATION) * 100);
  const finished = elapsed >= TOTAL_DURATION;

  function togglePlayback() {
    if (playing) {
      setPlaying(false);
      return;
    }
    startTimeRef.current = Date.now() - elapsed;
    setPlaying(true);
  }

  function replay() {
    startTimeRef.current = Date.now();
    setElapsed(0);
    setPlaying(true);
  }

  return (
    <section className="demo demo-frame" aria-label="30-second animated product demo">
      <div className="demo-shell">
        <header className="demo-toolbar">
          <div className="demo-brand">
            <img src="/insightpulse-logo.png" alt="InsightPulse" />
          </div>
          <span className="demo-mode-label">30-SECOND PRODUCT TOUR</span>
          <span className={`demo-live-label${playing ? " is-playing" : ""}`}>
            {finished ? "DEMO COMPLETE" : playing ? "NOW PLAYING" : "PAUSED"}
          </span>
        </header>

        <div className="demo-stage" key={scene.id} aria-live="polite">
          <SceneCopy scene={scene.id} />
          <SceneVisual scene={scene.id} />
          <span className="demo-scene-count">{String(sceneIndex + 1).padStart(2, "0")} / 05</span>
        </div>

        <footer className="demo-controls">
          <div className="demo-timeline-row">
            <span>{scene.label}</span>
            <span>{formatTime(elapsed)} <span aria-hidden="true">/</span> 0:30</span>
          </div>
          <div
            className="demo-timeline"
            role="progressbar"
            aria-label="Demo progress"
            aria-valuemin="0"
            aria-valuemax="100"
            aria-valuenow={Math.round(progress)}
          >
            <span style={{ width: `${progress}%` }} />
          </div>
          <div className="demo-control-actions">
            <span className="demo-content-note">SAMPLE DATA · NO RECORDING IS UPLOADED</span>
            <button type="button" onClick={finished ? replay : togglePlayback}>
              {finished ? "Replay demo ↻" : playing ? "Pause demo Ⅱ" : "Resume demo ▶"}
            </button>
          </div>
        </footer>
      </div>
    </section>
  );
}
