"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Sparkles, Radio, HardHat } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export default function IntelligencePage() {
  const { user, loading } = useAuth();
  const [alerts, setAlerts] = useState([]);
  const [longTerm, setLongTerm] = useState([]);
  const [q, setQ] = useState("");
  const [copilotRes, setCopilotRes] = useState(null);
  const [ingest, setIngest] = useState({ source_platform: "X / Twitter", author_handle: "", content: "" });

  const loadFeed = async () => {
    const res = await fetch("/api/intelligence", { credentials: "include" });
    if (res.ok) {
      const d = await res.json();
      setAlerts(d.alerts || []);
      setLongTerm(d.long_term || []);
    }
  };

  useEffect(() => { if (user && (user.role === "officer" || user.role === "admin")) loadFeed(); }, [user]);

  const askCopilot = async (question) => {
    setQ(question);
    setCopilotRes({ engine: "Analyzing...", answer: "Querying live database & forecasting engine..." });
    const res = await fetch("/api/copilot", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify({ question }),
    });
    const d = await res.json();
    setCopilotRes(d);
  };

  const handleIngest = async (e) => {
    e.preventDefault();
    const res = await fetch("/api/social-alerts", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify(ingest),
    });
    if (res.ok) { setIngest({ source_platform: "X / Twitter", author_handle: "", content: "" }); loadFeed(); }
  };

  const convertAlert = async (id) => {
    const res = await fetch(`/api/social-alerts/${id}/convert`, { method: "POST", credentials: "include" });
    const d = await res.json();
    alert(d.message || d.error);
    if (res.ok) loadFeed();
  };

  if (!loading && (!user || (user.role !== "officer" && user.role !== "admin"))) {
    return <div className="card" style={{ textAlign: "center" }}><h2>Officer / Admin Access Only</h2><Link href="/login" className="btn btn-primary" style={{ marginTop: "1rem" }}>Sign In</Link></div>;
  }

  return (
    <>
      <div className="page-header">
        <h1>Generative AI Governance Copilot &amp; Media Intelligence</h1>
        <p className="muted">Ask executive natural-language questions, monitor social media &amp; newspapers, and track long-term infrastructure works.</p>
      </div>

      <div className="card" style={{ marginBottom: "1.5rem", borderTop: "4px solid var(--primary)" }}>
        <h2 style={{ display: "flex", alignItems: "center", gap: ".5rem" }}><Sparkles size={20} style={{ color: "var(--primary)" }} /> Generative AI Governance Copilot</h2>
        <div style={{ display: "flex", gap: ".45rem", flexWrap: "wrap", margin: ".85rem 0" }}>
          {["Which departments have the highest pending complaints?", "Which areas are likely to generate complaints next month?", "Which complaints are likely to breach SLA?", "Which departments have the lowest citizen satisfaction?"].map((promptTxt) => (
            <button key={promptTxt} className="chip" onClick={() => askCopilot(promptTxt)}>{promptTxt}</button>
          ))}
        </div>
        <form className="quick-track-form" style={{ marginTop: 0 }} onSubmit={(e) => { e.preventDefault(); if (q.trim()) askCopilot(q); }}>
          <input type="text" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask any executive governance question..." required />
          <button type="submit" className="btn btn-primary">Ask Copilot</button>
        </form>
        {copilotRes && (
          <div className="live-preview-body" style={{ marginTop: "1rem", whiteSpace: "pre-line" }}>
            <div className="small muted" style={{ marginBottom: 6 }}>Engine: <strong>{copilotRes.engine}</strong></div>
            <div>{copilotRes.answer}</div>
          </div>
        )}
      </div>

      <div className="two-col-grid" style={{ marginBottom: "1.5rem" }}>
        <div className="card">
          <h3 style={{ display: "flex", alignItems: "center", gap: ".45rem", marginBottom: ".75rem" }}><Radio size={18} style={{ color: "var(--primary)" }} /> Social Media &amp; Newspaper Intelligence</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: ".85rem" }}>
            {alerts.map((a) => (
              <div key={a.id} className="info-box">
                <div style={{ display: "flex", justifyContent: "space-between" }}><strong>{a.source_platform} ({a.author_handle})</strong><span className={`badge badge-${a.urgency.toLowerCase()}`}>{a.urgency}</span></div>
                <p style={{ margin: ".4rem 0", fontSize: ".9rem" }}>&ldquo;{a.content}&rdquo;</p>
                <div className="small muted" style={{ marginBottom: ".5rem" }}>AI Detected: <strong>{a.detected_department}</strong> &bull; {a.detected_location}</div>
                {a.converted_ticket_id ? <Link href={`/track?ticket_id=${a.converted_ticket_id}`} className="badge badge-risk-low">Converted &rarr; {a.converted_ticket_id}</Link> : <button className="btn btn-sm btn-primary" onClick={() => convertAlert(a.id)}>Auto-Create Official Complaint</button>}
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h3>Ingest Media / Social Post</h3>
          <form onSubmit={handleIngest} style={{ marginTop: ".75rem" }}>
            <div className="form-group"><label>Source</label><select value={ingest.source_platform} onChange={(e) => setIngest({ ...ingest, source_platform: e.target.value })}><option>X / Twitter</option><option>Digital Newspaper</option><option>WhatsApp Bot</option><option>Community Forum</option></select></div>
            <div className="form-group"><label>Author / Publication</label><input type="text" value={ingest.author_handle} onChange={(e) => setIngest({ ...ingest, author_handle: e.target.value })} required /></div>
            <div className="form-group"><label>Content *</label><textarea rows={4} value={ingest.content} onChange={(e) => setIngest({ ...ingest, content: e.target.value })} required /></div>
            <button type="submit" className="btn btn-secondary btn-full">Analyze &amp; Add to Feed</button>
          </form>
        </div>
      </div>

      <div className="card">
        <h3 style={{ display: "flex", alignItems: "center", gap: ".45rem", marginBottom: ".75rem" }}><HardHat size={18} style={{ color: "var(--primary)" }} /> Long-Term Infrastructure Works Monitor</h3>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>Ticket</th><th>Project</th><th>Department</th><th>Milestone</th><th>Progress</th></tr></thead>
            <tbody>
              {longTerm.map((p) => (
                <tr key={p.ticket_id}>
                  <td><Link href={`/track?ticket_id=${p.ticket_id}`} className="ticket-link">{p.ticket_id}</Link></td>
                  <td><strong>{p.title}</strong><div className="small muted">{p.location_text}</div></td>
                  <td>{p.department}</td>
                  <td>{p.project_milestone || "In Execution"}</td>
                  <td style={{ minWidth: 140 }}><strong>{p.project_progress}%</strong><div className="meter-bar"><div className="meter-fill" style={{ width: `${p.project_progress}%` }} /></div></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
