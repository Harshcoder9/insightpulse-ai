import { useEffect, useRef, useState } from "react";
import "./App.css";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");

const CATEGORIES = {
  pain_point: { label: "Pain points", color: "#e5484d" },
  feature_request: { label: "Feature requests", color: "#f0a000" },
  bug: { label: "Bugs", color: "#8e4ec6" },
  positive_feedback: { label: "Positives", color: "#12a594" },
};

function apiUrl(path) {
  return `${API_BASE_URL}${path}`;
}

async function api(url, options) {
  const res = await fetch(apiUrl(url), options);
  if (!res.ok) throw new Error((await res.text()) || res.status);
  return res.json();
}

function formatTimestamp(seconds) {
  const total = Math.max(0, Math.floor(seconds));
  const minutes = Math.floor(total / 60);
  const remainder = String(total % 60).padStart(2, "0");
  return `${minutes}:${remainder}`;
}

export default function App() {
  const [companies, setCompanies] = useState([]);
  const [company, setCompany] = useState("");
  const [rows, setRows] = useState([]);
  const [filter, setFilter] = useState(null);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [version, setVersion] = useState(0);
  const [activeClip, setActiveClip] = useState(null);
  const [expandedInsightId, setExpandedInsightId] = useState(null);
  const [recommendationLoading, setRecommendationLoading] = useState({});
  const [recommendationErrors, setRecommendationErrors] = useState({});
  const mediaRef = useRef(null);

  useEffect(() => {
    api("/api/companies")
      .then((list) => {
        setCompanies(list);
        setCompany((c) => c || list[0] || "");
      })
      .catch((e) => setStatus(`Could not load workspaces: ${e.message}`));
  }, [version]);

  useEffect(() => {
    if (!company) return;
    let stale = false;
    setRows([]);
    setFilter(null);
    setActiveClip(null);
    setExpandedInsightId(null);
    setRecommendationErrors({});
    if (mediaRef.current) {
      mediaRef.current.pause();
      mediaRef.current.removeAttribute("src");
      mediaRef.current.load();
    }
    api(`/api/insights/${encodeURIComponent(company)}`)
      .then((data) => !stale && setRows(data.map((row) => ({
        ...row,
        recording_url: row.recording_url ? apiUrl(row.recording_url) : null,
      }))))
      .catch((e) => !stale && setStatus(`Could not load insights: ${e.message}`));
    return () => { stale = true; };
  }, [company, version]);

  async function upload(event) {
    event.preventDefault();
    const form = event.target;
    const data = new FormData(form);
    setBusy(true);
    setStatus("Processing... This may take a few minutes.");
    try {
      const { count } = await api("/api/process", { method: "POST", body: data });
      setStatus(`${count} insights saved.`);
      setCompany(data.get("company_id"));
      setVersion((v) => v + 1);
      form.reset();
    } catch (e) {
      setStatus(`Processing failed: ${e.message}`);
    }
    setBusy(false);
  }

  async function deleteWorkspace() {
    if (!company || busy || deleting) return;
    const confirmed = window.confirm(
      `Delete workspace "${company}" and all its interviews and insights? Uploaded recording files will be kept on disk.`
    );
    if (!confirmed) return;

    setDeleting(true);
    setStatus("");
    try {
      const result = await api(`/api/companies/${encodeURIComponent(company)}`, {
        method: "DELETE",
      });
      setStatus(
        `Workspace deleted (${result.deleted_interviews} interviews). Uploaded recording files were kept on disk.`
      );
      setCompany("");
      setRows([]);
      setFilter(null);
      setActiveClip(null);
      if (mediaRef.current) {
        mediaRef.current.pause();
        mediaRef.current.removeAttribute("src");
        mediaRef.current.load();
      }
      setVersion((v) => v + 1);
    } catch (e) {
      setStatus(`Workspace delete failed: ${e.message}`);
    } finally {
      setDeleting(false);
    }
  }

  async function loadRecommendation(row) {
    if (!row.id || row.recommendation || recommendationLoading[row.id]) return;
    setRecommendationLoading((loading) => ({ ...loading, [row.id]: true }));
    setRecommendationErrors((errors) => ({ ...errors, [row.id]: "" }));
    try {
      const result = await api(`/api/insights/${row.id}/recommendation`, {
        method: "POST",
      });
      setRows((currentRows) => currentRows.map((item) => (
        item.id === row.id ? { ...item, recommendation: result.recommendation } : item
      )));
    } catch (e) {
      setRecommendationErrors((errors) => ({ ...errors, [row.id]: e.message }));
    } finally {
      setRecommendationLoading((loading) => ({ ...loading, [row.id]: false }));
    }
  }

  function toggleInsightDetails(row) {
    if (expandedInsightId === row.id) {
      setExpandedInsightId(null);
      return;
    }
    setExpandedInsightId(row.id);
    loadRecommendation(row);
  }

  function playEvidence(row) {
    if (!row.recording_url || typeof row.evidence_start !== "number") return;
    setActiveClip(row);
    const player = mediaRef.current;
    if (!player) return;

    const source = new URL(row.recording_url, window.location.href).href;
    if (player.src === source) {
      player.currentTime = row.evidence_start;
      player.play().catch(() => setStatus("Could not play this recording."));
    } else {
      player.src = row.recording_url;
      player.load();
    }
  }

  function seekToActiveEvidence(event) {
    if (!activeClip) return;
    event.currentTarget.currentTime = activeClip.evidence_start;
    event.currentTarget.play().catch(() => setStatus("Could not play this recording."));
  }

  const count = (key) => rows.filter((r) => r.category === key).length;
  const shown = filter ? rows.filter((r) => r.category === filter) : rows;

  return (
    <main className="page">
      <header className="app-header">
        <a className="brand" href="#" aria-label="InsightPulse home">
          <img className="brand-image" src="/insightpulse-logo.png" alt="InsightPulse" />
        </a>
        <div className="workspace-actions">
          <label className="company-control">
            <span>Workspace</span>
            <select
              aria-label="Company"
              value={company}
              disabled={!companies.length || deleting}
              onChange={(e) => setCompany(e.target.value)}
            >
              {!companies.length && <option value="">No workspaces yet</option>}
              {companies.map((c) => <option key={c}>{c}</option>)}
            </select>
          </label>
          <button
            className="delete-workspace"
            type="button"
            disabled={!company || busy || deleting}
            onClick={deleteWorkspace}
          >
            {deleting ? "Deleting..." : "Delete workspace"}
          </button>
        </div>
      </header>

      <section className="dashboard-intro">
        <p className="eyebrow"><span /> CUSTOMER RESEARCH, MADE CLEAR</p>
        <h1>Hear the signal<br />in every conversation.</h1>
        <p className="intro-copy">Turn customer interviews into evidence-backed insights your team can act on.</p>
      </section>

      <section
        className={`upload-card${busy ? " is-processing" : ""}`}
        aria-labelledby="upload-heading"
        aria-hidden={busy}
        inert={busy}
      >
        <div className="upload-copy">
          <span className="upload-icon" aria-hidden="true">↑</span>
          <div>
            <p className="eyebrow">START WITH A CONVERSATION</p>
            <h2 id="upload-heading">Add an interview</h2>
            <p>Upload an audio or video recording to find the themes that matter.</p>
          </div>
        </div>
        <form onSubmit={upload}>
          <label className="field file-field">
            <span>Recording</span>
            <input type="file" name="file" accept="audio/*,video/*" required />
          </label>
          <label className="field">
            <span>Company ID</span>
            <input name="company_id" placeholder="e.g. acme" required />
          </label>
          <label className="field">
            <span>Interview ID</span>
            <input name="interview_id" placeholder="e.g. interview-01" required />
          </label>
          <label className="field">
            <span>Language</span>
            <select name="language" aria-label="Language">
              <option value="english">English</option>
              <option value="hinglish">Hinglish</option>
            </select>
          </label>
          <button disabled={busy}>{busy ? "Processing..." : "Analyse recording"} <span aria-hidden="true">↗</span></button>
        </form>
      </section>
      {busy && (
        <section className="analysis-progress" role="status" aria-live="polite">
          <span className="progress-spinner" aria-hidden="true" />
          <div>
            <p className="eyebrow">ANALYSIS IN PROGRESS</p>
            <h2>Listening for customer insights</h2>
            <p>Your recording is being transcribed and analyzed. This may take a few minutes.</p>
          </div>
          <div className="progress-track" aria-hidden="true"><span /></div>
        </section>
      )}
      <p className="status-message" role="status">{busy ? "" : status}</p>

      {activeClip && (
        <section className="source-player" aria-label="Recording evidence player">
          <div>
            <p className="eyebrow">SOURCE EVIDENCE</p>
            <h2>{activeClip.insight}</h2>
            <span>Interview {activeClip.interview} · near {formatTimestamp(activeClip.evidence_start)}</span>
          </div>
          {activeClip.recording_type.startsWith("video/") ? (
            <video
              ref={mediaRef}
              controls
              preload="metadata"
              onLoadedMetadata={seekToActiveEvidence}
              aria-label="Interview recording"
            />
          ) : (
            <audio
              ref={mediaRef}
              controls
              preload="metadata"
              onLoadedMetadata={seekToActiveEvidence}
              aria-label="Interview recording"
            />
          )}
        </section>
      )}

      <div className="pulse">
        {Object.entries(CATEGORIES).map(([key, c]) => (
          <button
            key={key}
            className="segment"
            style={{ flexGrow: count(key) + 0.6, "--c": c.color }}
            aria-pressed={filter === key}
            onClick={() => setFilter(filter === key ? null : key)}
          >
            <strong>{count(key)}</strong>
            <span className="metric-label"><i />{c.label}</span>
          </button>
        ))}
      </div>

      <section className="insights-section" aria-labelledby="insights-heading">
        <div className="section-heading">
          <div>
            <p className="eyebrow">WHAT CUSTOMERS ARE SAYING</p>
            <h2 id="insights-heading">{filter ? CATEGORIES[filter].label : "Interview insights"}</h2>
          </div>
          <span className="result-count">{shown.length} {shown.length === 1 ? "insight" : "insights"}</span>
        </div>
        {shown.length === 0 && <p className="empty-state">No insights found.</p>}
        <ul>
          {shown.map((r) => (
            <li key={r.id} style={{ "--c": CATEGORIES[r.category]?.color }}>
              <div className="insight-topline">
                <span className="category-tag"><i />{CATEGORIES[r.category]?.label}</span>
                {r.severity && <span className={`severity severity-${r.severity.toLowerCase()}`}>{r.severity} priority</span>}
              </div>
              <h3>{r.insight}</h3>
              <button
                className="view-details"
                type="button"
                aria-expanded={expandedInsightId === r.id}
                onClick={() => toggleInsightDetails(r)}
              >
                {expandedInsightId === r.id ? "Hide details" : "View AI suggestion"}
              </button>
              {expandedInsightId === r.id && (
                <div className="insight-details">
                  <p className="eyebrow">AI SUGGESTION · THIS INTERVIEW</p>
                  {recommendationLoading[r.id] ? (
                    <p role="status">Finding relevant interview context...</p>
                  ) : recommendationErrors[r.id] ? (
                    <div>
                      <p role="alert">Could not generate a suggestion: {recommendationErrors[r.id]}</p>
                      <button
                        className="retry-recommendation"
                        type="button"
                        onClick={() => loadRecommendation(r)}
                      >
                        Try again
                      </button>
                    </div>
                  ) : (
                    <>
                      <p>{r.recommendation || "No suggestion is available yet."}</p>
                      <small>These are AI-generated suggestions from this recording. Review before acting.</small>
                    </>
                  )}
                </div>
              )}
              {r.recording_url && typeof r.evidence_start === "number" && (
                <button className="play-evidence" onClick={() => playEvidence(r)}>
                  Play near {formatTimestamp(r.evidence_start)}
                  {r.evidence_precision === "chunk" && " · approximate"}
                </button>
              )}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
