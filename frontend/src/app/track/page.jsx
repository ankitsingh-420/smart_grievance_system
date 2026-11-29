"use client";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Search } from "lucide-react";

const STEPS = ["Registered", "Assigned", "Field Inspection", "Supervisory QA", "Resolved", "Closed"];

function TrackContent() {
  const sp = useSearchParams();
  const [query, setQuery] = useState(sp.get("ticket_id") || "");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [rating, setRating] = useState(5);
  const [feedback, setFeedback] = useState("");

  const loadTicket = async (tid) => {
    const clean = (tid || "").trim().toUpperCase();
    if (!clean) return;
    setError("");
    const res = await fetch(`/api/complaints/${encodeURIComponent(clean)}`, { credentials: "include" });
    const d = await res.json();
    if (!res.ok) { setData(null); setError(d.error || "Ticket not found."); return; }
    setData(d);
  };

  useEffect(() => {
    const initial = sp.get("ticket_id");
    if (initial) { setQuery(initial); loadTicket(initial); }
  }, [sp]);

  const confirmTicket = async () => {
    const r = await fetch(`/api/complaints/${data.ticket.ticket_id}/confirm`, { method: "POST", credentials: "include" });
    const d = await r.json();
    alert(d.message || d.error);
    if (r.ok) loadTicket(data.ticket.ticket_id);
  };

  const reopenTicket = async () => {
    const reason = prompt("Why are you reopening this grievance?", "Issue not resolved satisfactorily.");
    if (!reason) return;
    const r = await fetch(`/api/complaints/${data.ticket.ticket_id}/reopen`, {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify({ reason }),
    });
    const d = await r.json();
    alert(d.message || d.error);
    if (r.ok) loadTicket(data.ticket.ticket_id);
  };

  const submitFeedback = async (e) => {
    e.preventDefault();
    const r = await fetch(`/api/complaints/${data.ticket.ticket_id}/feedback`, {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify({ rating, feedback }),
    });
    const d = await r.json();
    if (r.ok) loadTicket(data.ticket.ticket_id); else alert(d.error || "Sign in required.");
  };

  const t = data?.ticket;
  let activeIdx = 0, isAlert = false;
  if (t) {
    if (t.status === "Assigned") activeIdx = 1;
    else if (t.status === "Field Inspection" || t.status === "In Progress") activeIdx = 2;
    else if (t.status === "Supervisory Verification" || t.status === "Quality Check") activeIdx = 3;
    else if (t.status === "Resolved") activeIdx = 4;
    else if (t.status === "Closed") activeIdx = 5;
    else if (t.status === "Escalated" || t.status === "Reopened") { activeIdx = 2; isAlert = true; }
    else if (t.status.includes("Fake") || t.status.includes("Duplicate")) { activeIdx = 1; isAlert = true; }
  }

  const rRadius = 46, circ = 2 * Math.PI * rRadius;
  const score = t?.authenticity_score ?? 100;
  const gaugeColor = score >= 70 ? "#10b981" : score >= 45 ? "#f59e0b" : "#ef4444";

  return (
    <>
      <div className="page-header">
        <h1>Real-Time Grievance Tracker &amp; AI Work Verification</h1>
        <p className="muted">Inspect full 6-step lifecycle, SVG AI trust gauge, Before/After work photos, AI QA score, and confirm or reopen closure.</p>
      </div>
      <div className="card">
        <form className="quick-track-form" style={{ marginTop: 0 }} onSubmit={(e) => { e.preventDefault(); loadTicket(query); }}>
          <input type="text" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Enter Ticket ID (e.g. GRV-2026-1001)" required />
          <button type="submit" className="btn btn-primary"><Search size={16} /> Track</button>
        </form>
      </div>

      {error && <div className="card alert-danger" style={{ marginTop: "1rem" }}>{error}</div>}

      {t && (
        <div style={{ marginTop: "1.5rem" }}>
          <div className="card">
            <div className="track-hero-grid">
              <div>
                <span className="ticket-id-big">{t.ticket_id}</span>
                <span className="status-pill status-lg" style={{ marginLeft: 8 }}>{t.status}</span>
                <span className="badge badge-medium" style={{ marginLeft: 6 }}>Channel: {t.channel || "Portal"}</span>
                <h2 style={{ margin: "8px 0 4px" }}>{t.title}</h2>
                <p className="muted small">Submitted by <strong>{t.citizen_name}</strong> on {t.created_at} &bull; {t.location_text}</p>
                <div style={{ marginTop: 8 }}>
                  <span className={`badge badge-${t.priority.toLowerCase()}`}>{t.priority} Priority ({t.priority_score}/100)</span>
                </div>
              </div>
              <div className="gauge-wrap">
                <svg className="gauge-svg" viewBox="0 0 110 110">
                  <circle className="gauge-bg" cx="55" cy="55" r={rRadius} />
                  <circle className="gauge-arc" cx="55" cy="55" r={rRadius} stroke={gaugeColor} strokeDasharray={circ} strokeDashoffset={circ - (score / 100) * circ} />
                </svg>
                <div className="gauge-text"><div className="gauge-score" style={{ color: gaugeColor }}>{score}%</div><div className="gauge-sub">AI Trust</div></div>
                <span className={`badge badge-risk-${t.fake_risk_level.toLowerCase()}`}>{t.fake_risk_level} Fake Risk</span>
              </div>
            </div>

            <div className="stepper">
              {STEPS.map((label, i) => {
                const cls = i < activeIdx ? "done" : i === activeIdx ? (isAlert ? "alert" : activeIdx === 5 ? "done" : "active") : "";
                return (
                  <div key={label} className={`step ${cls}`}>
                    <div className="step-circle">{i < activeIdx || (i === 5 && activeIdx === 5) ? "✓" : i + 1}</div>
                    <div className="step-label">{label}</div>
                  </div>
                );
              })}
            </div>

            {t.ai_summary && <div className="info-box" style={{ marginBottom: ".85rem" }}><strong>AI Summary:</strong> {t.ai_summary}</div>}
            {t.is_duplicate ? <div className="alert-warn"><strong>Duplicate ({t.duplicate_score}%):</strong> Linked to <Link href={`/track?ticket_id=${t.duplicate_of}`} className="mono">{t.duplicate_of}</Link></div> : null}
            <p style={{ marginTop: ".75rem" }}>{t.description}</p>

            {t.is_long_term ? (
              <div className="info-box" style={{ marginTop: "1rem", borderLeft: "4px solid var(--primary)" }}>
                <div style={{ display: "flex", justifyContent: "space-between" }}><strong>Long-Term Infrastructure Progress</strong><strong>{t.project_progress}%</strong></div>
                <div className="meter-bar" style={{ margin: "6px 0" }}><div className="meter-fill" style={{ width: `${t.project_progress}%` }} /></div>
                <div className="small muted">Milestone: {t.project_milestone || "In Execution"}</div>
              </div>
            ) : null}

            {t.qa_score !== null && t.qa_score !== undefined && (
              <div className="info-box" style={{ marginTop: "1rem", borderLeft: "4px solid #10b981" }}>
                <strong>AI Quality Assurance Audit: {t.qa_score}/100 ({t.qa_status})</strong>
                <div className="small muted">{t.qa_notes}</div>
              </div>
            )}

            {(t.image_filename || t.after_image_filename) && (
              <div className="form-row" style={{ marginTop: "1rem" }}>
                {t.image_filename && <div className="info-box"><strong>Before-Work Photo:</strong><br /><img src={`/uploads/${t.image_filename}`} alt="Before" style={{ maxWidth: "100%", maxHeight: 220, borderRadius: 8, marginTop: 6 }} /></div>}
                {t.after_image_filename && <div className="info-box"><strong>After-Work Verification Photo:</strong><br /><img src={`/uploads/${t.after_image_filename}`} alt="After" style={{ maxWidth: "100%", maxHeight: 220, borderRadius: 8, marginTop: 6 }} /></div>}
              </div>
            )}

            <div className="info-grid" style={{ marginTop: "1.25rem" }}>
              <div className="info-box"><div className="muted small">Department</div><strong>{t.department}</strong><div className="small muted">{t.zonal_office}</div></div>
              <div className="info-box"><div className="muted small">Assigned Officer</div><strong>{t.assigned_officer}</strong><div className="small muted">ML Confidence: {Math.round(t.ai_confidence * 100)}%</div></div>
              <div className="info-box"><div className="muted small">SLA Deadline</div><strong>{t.sla_hours} Hours</strong><div className={`small ${t.is_escalated ? "text-danger" : "muted"}`}>{t.is_escalated ? "SLA BREACHED" : t.sla_deadline}</div></div>
            </div>
          </div>

          {t.status === "Resolved" && (
            <div className="card" style={{ marginTop: "1rem", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: ".75rem" }}>
              <div><strong>Satisfied with the field resolution?</strong><div className="small muted">Confirm to close, or reopen for supervisory audit.</div></div>
              <div style={{ display: "flex", gap: ".5rem" }}>
                <button className="btn btn-primary btn-sm" onClick={confirmTicket}>Confirm &amp; Close</button>
                <button className="btn btn-sm" style={{ background: "#ef4444", color: "#fff" }} onClick={reopenTicket}>Reopen Complaint</button>
              </div>
            </div>
          )}

          {(t.status === "Resolved" || t.status === "Closed") && !t.citizen_rating && (
            <div className="card" style={{ marginTop: "1rem" }}>
              <h3>Rate Resolution Quality</h3>
              <form className="form-row" style={{ marginTop: ".75rem" }} onSubmit={submitFeedback}>
                <select value={rating} onChange={(e) => setRating(Number(e.target.value))}>
                  <option value={5}>5 - Excellent</option><option value={4}>4 - Good</option><option value={3}>3 - Average</option><option value={2}>2 - Poor</option><option value={1}>1 - Very Poor</option>
                </select>
                <input type="text" value={feedback} onChange={(e) => setFeedback(e.target.value)} placeholder="Share your feedback..." />
                <button type="submit" className="btn btn-primary">Submit Feedback</button>
              </form>
            </div>
          )}

          <div className="card" style={{ marginTop: "1rem" }}>
            <h3>Live Audit &amp; Resolution Timeline</h3>
            <div className="timeline">
              {data.timeline.map((ev) => (
                <div key={ev.id} className="timeline-item">
                  <div className="timeline-dot" />
                  <div className="timeline-body">
                    <div><strong>{ev.event_type}</strong> <span className="muted small">&bull; {ev.actor} &bull; {ev.created_at}</span></div>
                    <div>{ev.message}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </>
  );
}

export default function TrackPage() {
  return <Suspense fallback={<div className="card">Loading tracker...</div>}><TrackContent /></Suspense>;
}
