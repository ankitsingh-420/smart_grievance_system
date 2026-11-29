"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Cpu, Send, FolderHeart, ShieldCheck, UserPlus, LogIn, Award, Search, Gauge, Trophy, AlertTriangle, Inbox, CheckCircle2, CopyCheck, ShieldAlert, Flame, ArrowRight } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export default function HomePage() {
  const { user } = useAuth();
  const router = useRouter();
  const [data, setData] = useState(null);
  const [quickId, setQuickId] = useState("");

  useEffect(() => {
    fetch("/api/public/overview")
      .then((r) => r.json())
      .then(setData)
      .catch(() => {});
  }, []);

  const stats = data?.stats || { total: 0, resolved: 0, duplicates_caught: 0, fake_flagged: 0, escalated: 0 };
  const gov = data?.governance;
  const recent = data?.recent || [];

  return (
    <>
      <section className="hero">
        <div className="hero-content">
          <span className="pill"><Cpu size={14} /> AI-Powered Public Governance</span>
          <h1>Smart Grievance Redressal &amp; Fake Complaint Detection</h1>
          <p>A secure, role-based civic governance platform where citizens submit multi-channel &amp; Voice AI grievances, AI detects duplicates and manipulated photos, department officers resolve scoped queues with Before/After QA, and live scorecards rank every department.</p>
          <div className="hero-actions">
            {user ? (
              <>
                {(user.role === "citizen" || user.role === "admin") && (
                  <>
                    <Link href="/submit" className="btn btn-primary"><Send size={16} /> Lodge a Grievance</Link>
                    <Link href="/my-grievances" className="btn btn-outline"><FolderHeart size={16} /> My Grievances</Link>
                  </>
                )}
                {(user.role === "officer" || user.role === "admin") && (
                  <Link href="/dashboard" className="btn btn-secondary"><ShieldCheck size={16} /> Officer Queue</Link>
                )}
              </>
            ) : (
              <>
                <Link href="/register" className="btn btn-primary"><UserPlus size={16} /> Citizen Sign Up</Link>
                <Link href="/login" className="btn btn-outline"><LogIn size={16} /> Sign In (Citizen / Officer / Admin)</Link>
              </>
            )}
            <Link href="/governance" className="btn btn-secondary"><Award size={16} /> Dept Scorecard</Link>
          </div>
        </div>

        <div className="hero-track-card">
          <h3><Search size={18} style={{ color: "var(--primary)" }} /> Quick Ticket Lookup</h3>
          <p className="muted small">Enter any Tracking ID for real-time status &amp; AI verification report.</p>
          <form className="quick-track-form" onSubmit={(e) => { e.preventDefault(); if (quickId.trim()) router.push(`/track?ticket_id=${encodeURIComponent(quickId.trim().toUpperCase())}`); }}>
            <input type="text" value={quickId} onChange={(e) => setQuickId(e.target.value)} placeholder="e.g. GRV-2026-1001" required />
            <button type="submit" className="btn btn-primary">Track</button>
          </form>
          <div className="sample-ids">
            Demo tickets:{" "}
            <Link href="/track?ticket_id=GRV-2026-1001" className="mono">GRV-2026-1001</Link> &bull;{" "}
            <Link href="/track?ticket_id=GRV-2026-1003" className="mono">GRV-2026-1003</Link> &bull;{" "}
            <Link href="/track?ticket_id=GRV-2026-1004" className="mono">GRV-2026-1004</Link>
          </div>
        </div>
      </section>

      {gov && (
        <section className="gov-highlight-grid">
          <div className="kpi-card kpi-info">
            <div className="kpi-top"><span className="kpi-label">City Governance Index</span><span className="kpi-icon"><Gauge size={18} /></span></div>
            <div className="kpi-value">{gov.city_governance_index} / 100</div>
            <div className="small muted"><Link href="/governance">View full department rankings &rarr;</Link></div>
          </div>
          <div className="kpi-card kpi-success">
            <div className="kpi-top"><span className="kpi-label">Top Performing Department</span><span className="kpi-icon"><Trophy size={18} /></span></div>
            <div style={{ fontSize: "1.08rem", fontWeight: 800, marginTop: 4 }}>{gov.top_department.department}</div>
            <div className="small text-success">Grade {gov.top_department.grade} ({gov.top_department.governance_score}/100)</div>
          </div>
          <div className="kpi-card kpi-danger">
            <div className="kpi-top"><span className="kpi-label">Needs Immediate Attention</span><span className="kpi-icon"><AlertTriangle size={18} /></span></div>
            <div style={{ fontSize: "1.08rem", fontWeight: 800, marginTop: 4 }}>{gov.bottom_department.department}</div>
            <div className="small text-danger">Grade {gov.bottom_department.grade} ({gov.bottom_department.governance_score}/100)</div>
          </div>
        </section>
      )}

      <section className="kpi-grid">
        <div className="kpi-card"><div className="kpi-top"><span className="kpi-label">Total Grievances</span><span className="kpi-icon"><Inbox size={18} /></span></div><div className="kpi-value">{stats.total}</div></div>
        <div className="kpi-card kpi-success"><div className="kpi-top"><span className="kpi-label">Resolved Tickets</span><span className="kpi-icon"><CheckCircle2 size={18} /></span></div><div className="kpi-value">{stats.resolved}</div></div>
        <div className="kpi-card kpi-info"><div className="kpi-top"><span className="kpi-label">Duplicates Caught</span><span className="kpi-icon"><CopyCheck size={18} /></span></div><div className="kpi-value">{stats.duplicates_caught}</div></div>
        <div className="kpi-card kpi-danger"><div className="kpi-top"><span className="kpi-label">Fake / Manipulated</span><span className="kpi-icon"><ShieldAlert size={18} /></span></div><div className="kpi-value">{stats.fake_flagged}</div></div>
        <div className="kpi-card kpi-warn"><div className="kpi-top"><span className="kpi-label">Auto-Escalated (SLA)</span><span className="kpi-icon"><Flame size={18} /></span></div><div className="kpi-value">{stats.escalated}</div></div>
      </section>

      <section className="recent-section">
        <div className="section-head">
          <h2>Recent Public Transparency Log</h2>
          <Link href="/governance" className="btn btn-sm btn-secondary">Department Leaderboard <ArrowRight size={14} /></Link>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>Ticket ID</th><th>Issue</th><th>Department</th><th>Priority</th><th>Authenticity</th><th>Status</th></tr></thead>
            <tbody>
              {recent.map((item) => (
                <tr key={item.ticket_id}>
                  <td><Link href={`/track?ticket_id=${item.ticket_id}`} className="ticket-link">{item.ticket_id}</Link></td>
                  <td><strong>{item.title}</strong><div className="muted small">{item.location_text}</div></td>
                  <td>{item.department}</td>
                  <td><span className={`badge badge-${item.priority.toLowerCase()}`}>{item.priority}</span></td>
                  <td><span className={`badge badge-risk-${item.fake_risk_level.toLowerCase()}`}>{item.authenticity_score}/100 ({item.fake_risk_level})</span></td>
                  <td><span className="status-pill">{item.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
