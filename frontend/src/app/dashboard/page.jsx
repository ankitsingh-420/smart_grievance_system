"use client";
import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { Sparkles, Award } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const DEFAULT_DEPTS = [
  "Municipal Engineering & Drainage", "Roads & Public Works (PWD)", "Electricity & Street Lighting",
  "Water Supply & Sanitation", "Public Health & Safety", "Social Welfare & Pensions", "General Administration"
];

export default function DashboardPage() {
  const { user, loading } = useAuth();
  const [complaints, setComplaints] = useState([]);
  const [allDepts, setAllDepts] = useState(DEFAULT_DEPTS);
  const [filters, setFilters] = useState({ q: "", state_ut: "", district: "", department: "", priority: "", risk: "", status: "" });
  const [hierarchy, setHierarchy] = useState(null);
  const [qaTicket, setQaTicket] = useState(null);
  const [qaNotes, setQaNotes] = useState("");
  const [qaFile, setQaFile] = useState(null);

  const loadData = useCallback(async () => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => { if (v) params.set(k, v); });
    const res = await fetch("/api/complaints?" + params.toString(), { credentials: "include" });
    if (res.ok) {
      const d = await res.json();
      setComplaints(d.complaints || []);
    }
  }, [filters]);

  useEffect(() => {
    fetch("/api/departments").then((r) => r.json()).then((d) => { if (d.names?.length) setAllDepts(d.names); }).catch(() => {});
    fetch("/api/india-hierarchy").then((r) => r.json()).then(setHierarchy).catch(() => {});
  }, []);
  useEffect(() => { if (user && (user.role === "officer" || user.role === "state_admin" || user.role === "admin")) loadData(); }, [user, loadData]);

  const updateStatus = async (tid, status) => {
    const notes = prompt(`Optional note for marking ${tid} as "${status}":`, "");
    if (notes === null) return;
    const res = await fetch(`/api/complaints/${tid}/status`, {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify({ status, notes }),
    });
    if (res.ok) loadData(); else alert("Update failed.");
  };

  const aiDraftReply = async (tid) => {
    const res = await fetch(`/api/complaints/${tid}/ai-draft`, { method: "POST", credentials: "include" });
    const d = await res.json();
    if (!res.ok) { alert(d.error || "Draft failed."); return; }
    const edited = prompt(`[${d.engine}]\nReview/edit AI draft for ${tid}. Click OK to save & mark In Progress:`, d.draft);
    if (edited === null) return;
    await fetch(`/api/complaints/${tid}/status`, {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify({ status: "In Progress", notes: edited }),
    });
    loadData();
  };

  const submitQaResolve = async (e) => {
    e.preventDefault();
    const fd = new FormData();
    fd.append("notes", qaNotes);
    if (qaFile) fd.append("after_image", qaFile);
    const res = await fetch(`/api/complaints/${qaTicket}/resolve-qa`, { method: "POST", credentials: "include", body: fd });
    const d = await res.json();
    if (res.ok) {
      alert(`${d.message}\n${d.qa.qa_notes}`);
      setQaTicket(null); setQaNotes(""); setQaFile(null); loadData();
    } else alert(d.error || "QA Resolve failed.");
  };

  const reassignDept = async (tid) => {
    const choice = prompt(`Select department number for ${tid}:\n` + allDepts.map((d, i) => `${i + 1}. ${d}`).join("\n"));
    const idx = parseInt(choice, 10) - 1;
    if (isNaN(idx) || idx < 0 || idx >= allDepts.length) return;
    const res = await fetch(`/api/complaints/${tid}/reassign`, {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify({ department: allDepts[idx] }),
    });
    if (res.ok) loadData();
  };

  if (!loading && (!user || (user.role !== "officer" && user.role !== "state_admin" && user.role !== "admin"))) {
    return <div className="card" style={{ textAlign: "center", padding: "2rem" }}><h2>Officer / Admin Access Only</h2><p className="muted" style={{ margin: ".75rem 0 1.25rem" }}>Sign in with an Officer or Chief Admin account to manage tickets.</p><Link href="/login" className="btn btn-primary">Sign In</Link></div>;
  }

  return (
    <>
      <div className="page-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: ".75rem" }}>
        <div>
          <h1>{user?.role === "admin" ? "National Admin Ticket Control (All 28 States & 8 UTs)" : user?.role === "state_admin" ? `${user?.state_ut} — State/UT Nodal Queue` : `${user?.department} (${user?.state_ut || "All"}) — Officer Queue`}</h1>
          <p className="muted">Signed in as <strong>{user?.full_name}</strong></p>
        </div>
        <div style={{ display: "flex", gap: ".5rem" }}>
          <Link href="/intelligence" className="btn btn-sm btn-primary"><Sparkles size={15} /> AI Copilot</Link>
          <Link href="/governance" className="btn btn-sm btn-secondary"><Award size={15} /> Scorecard</Link>
        </div>
      </div>

      <div className="card filter-bar" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))" }}>
        <input type="text" placeholder="Search ticket, title..." value={filters.q} onChange={(e) => setFilters({ ...filters, q: e.target.value })} />
        {user?.role === "admin" && (
          <select value={filters.state_ut} onChange={(e) => setFilters({ ...filters, state_ut: e.target.value, district: "" })}>
            <option value="">All States &amp; UTs (36)</option>
            <optgroup label="28 States">{(hierarchy?.states || []).map((s) => <option key={s} value={s}>{s}</option>)}</optgroup>
            <optgroup label="8 Union Territories">{(hierarchy?.union_territories || []).map((u) => <option key={u} value={u}>{u} (UT)</option>)}</optgroup>
          </select>
        )}
        {(user?.role === "admin" || user?.role === "state_admin") && (
          <select value={filters.district} onChange={(e) => setFilters({ ...filters, district: e.target.value })}>
            <option value="">All Districts</option>
            {(hierarchy?.regions?.[user?.role === "state_admin" ? user.state_ut : filters.state_ut]?.districts || []).map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        )}
        <select disabled={user?.role === "officer"} value={filters.department} onChange={(e) => setFilters({ ...filters, department: e.target.value })}>
          <option value="">All Departments</option>
          {allDepts.map((d) => <option key={d} value={d}>{d}</option>)}
        </select>
        <select value={filters.priority} onChange={(e) => setFilters({ ...filters, priority: e.target.value })}>
          <option value="">All Priorities</option><option>Critical</option><option>High</option><option>Medium</option><option>Low</option>
        </select>
        <select value={filters.risk} onChange={(e) => setFilters({ ...filters, risk: e.target.value })}>
          <option value="">All Fake Risk</option><option value="High">High</option><option value="Medium">Medium</option><option value="Low">Low</option>
        </select>
        <select value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })}>
          <option value="">All Statuses</option><option>Assigned</option><option>Field Inspection</option><option>In Progress</option><option>Escalated</option><option>Resolved</option><option>Closed</option>
        </select>
        <button className="btn btn-primary btn-sm" onClick={loadData}>Refresh</button>
      </div>

      <div className="table-wrap" style={{ marginTop: "1rem" }}>
        <table className="data-table">
          <thead><tr><th>Ticket &amp; Channel</th><th>Complaint</th><th>Department</th><th>Priority &amp; SLA</th><th>AI Trust &amp; QA</th><th>Status</th><th>Actions</th></tr></thead>
          <tbody>
            {complaints.map((t) => (
              <tr key={t.ticket_id}>
                <td><Link href={`/track?ticket_id=${t.ticket_id}`} className="ticket-link">{t.ticket_id}</Link><div className="small muted">{t.channel || "Portal"}</div></td>
                <td><strong>{t.title}</strong><div className="small muted"><strong>{t.district || "District"}, {t.state_ut || "India"}</strong> ({t.region_type || "State"}) &bull; {t.location_text}</div></td>
                <td><strong>{t.department}</strong><div className="small muted">{t.assigned_officer}</div></td>
                <td>
                  <span className={`badge badge-${t.priority.toLowerCase()}`}>{t.priority}</span>
                  {t.is_escalated ? <div className="small text-danger">SLA Breached</div> : t.sla_risk ? <div className="small" style={{ color: "#d97706", fontWeight: 700 }}>At Risk ({t.sla_risk.elapsed_pct}%)</div> : <div className="small muted">SLA: {t.sla_hours}h</div>}
                </td>
                <td>
                  <span className={`badge badge-risk-${t.fake_risk_level.toLowerCase()}`}>{t.authenticity_score}/100</span>
                  {t.qa_score !== null && t.qa_score !== undefined && <div className="small text-success">QA: {t.qa_score}/100</div>}
                </td>
                <td><span className="status-pill">{t.status}</span></td>
                <td>
                  <div className="action-btns">
                    <button className="btn btn-sm" style={{ background: "linear-gradient(135deg,#6366f1,#0d9488)", color: "#fff" }} onClick={() => aiDraftReply(t.ticket_id)}>AI Draft Reply</button>
                    <button className="btn btn-sm btn-primary" onClick={() => setQaTicket(t.ticket_id)}>Resolve + QA Photo</button>
                    <button className="btn btn-sm btn-secondary" onClick={() => updateStatus(t.ticket_id, "Field Inspection")}>Field Inspect</button>
                    {user?.role === "admin" && <button className="btn btn-sm" style={{ background: "#0284c7", color: "#fff" }} onClick={() => reassignDept(t.ticket_id)}>Reassign Dept</button>}
                    <button className="btn btn-sm" style={{ background: "#ef4444", color: "#fff" }} onClick={() => updateStatus(t.ticket_id, "Rejected (Fake)")}>Reject Fake</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {qaTicket && (
        <div className="card" style={{ position: "fixed", top: "50%", left: "50%", transform: "translate(-50%,-50%)", width: 460, maxWidth: "92vw", zIndex: 1100, border: "2px solid var(--primary)", boxShadow: "var(--shadow-lg)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: ".75rem" }}>
            <h3>Resolve {qaTicket} + AI QA</h3>
            <button onClick={() => setQaTicket(null)} style={{ background: "none", border: "none", fontSize: "1.4rem", cursor: "pointer", color: "var(--text)" }}>&times;</button>
          </div>
          <form onSubmit={submitQaResolve}>
            <div className="form-group"><label>Action Taken / Resolution Remarks *</label><textarea rows={3} value={qaNotes} onChange={(e) => setQaNotes(e.target.value)} required /></div>
            <div className="form-group"><label>After-Work Verification Photo</label><input type="file" accept="image/*" onChange={(e) => setQaFile(e.target.files?.[0] || null)} /></div>
            <button type="submit" className="btn btn-primary btn-full">Run AI Work Verification &amp; Resolve</button>
          </form>
        </div>
      )}
    </>
  );
}
