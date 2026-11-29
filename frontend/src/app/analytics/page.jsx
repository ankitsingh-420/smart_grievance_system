"use client";
import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { useAuth } from "@/context/AuthContext";

export default function AnalyticsPage() {
  const { user, loading } = useAuth();
  const [data, setData] = useState(null);
  const [hierarchy, setHierarchy] = useState(null);
  const [stateFilter, setStateFilter] = useState("");
  const [districtFilter, setDistrictFilter] = useState("");

  useEffect(() => {
    fetch("/api/india-hierarchy").then((r) => r.json()).then(setHierarchy).catch(() => {});
  }, []);

  const loadAnalytics = useCallback(async () => {
    const params = new URLSearchParams();
    if (stateFilter) params.set("state_ut", stateFilter);
    if (districtFilter) params.set("district", districtFilter);
    const res = await fetch("/api/analytics?" + params.toString(), { credentials: "include" });
    if (res.ok) setData(await res.json());
  }, [stateFilter, districtFilter]);

  useEffect(() => {
    if (user && (user.role === "officer" || user.role === "state_admin" || user.role === "admin")) {
      loadAnalytics();
    }
  }, [user, loadAnalytics]);

  if (!loading && (!user || (user.role !== "officer" && user.role !== "state_admin" && user.role !== "admin"))) {
    return <div className="card" style={{ textAlign: "center" }}><h2>Officer / Admin Access Only</h2><Link href="/login" className="btn btn-primary" style={{ marginTop: "1rem" }}>Sign In</Link></div>;
  }
  if (!data) return <div className="card">Loading Predictive Analytics...</div>;

  const s = data.summary;
  const activeState = user?.role === "state_admin" ? user.state_ut : stateFilter;

  return (
    <>
      <div className="page-header">
        <h1>State-Wise &amp; District-Wise Predictive Analytics</h1>
        <p className="muted">Filter live KPIs, SLA Watchlist, and 30-day forecasts across All India, any State/Union Territory, or any District.</p>
      </div>

      {/* State & District Analytics Filter Bar */}
      {(user?.role === "admin" || user?.role === "state_admin") && (
        <div className="card" style={{ marginBottom: "1.25rem", display: "flex", gap: ".75rem", flexWrap: "wrap", alignItems: "center" }}>
          <strong className="small">Scope Filter:</strong>
          {user?.role === "admin" && (
            <select style={{ maxWidth: 260 }} value={stateFilter} onChange={(e) => { setStateFilter(e.target.value); setDistrictFilter(""); }}>
              <option value="">All India (28 States &amp; 8 UTs)</option>
              <optgroup label="28 States">{(hierarchy?.states || []).map((st) => <option key={st} value={st}>{st}</option>)}</optgroup>
              <optgroup label="8 Union Territories">{(hierarchy?.union_territories || []).map((ut) => <option key={ut} value={ut}>{ut} (UT)</option>)}</optgroup>
            </select>
          )}
          <select style={{ maxWidth: 260 }} value={districtFilter} onChange={(e) => setDistrictFilter(e.target.value)} disabled={!activeState}>
            <option value="">{activeState ? `All Districts in ${activeState}` : "Select a State/UT first"}</option>
            {(hierarchy?.regions?.[activeState]?.districts || []).map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
          {(stateFilter || districtFilter) && (
            <button className="btn btn-sm btn-secondary" onClick={() => { setStateFilter(""); setDistrictFilter(""); }}>Reset to All India</button>
          )}
        </div>
      )}

      <section className="kpi-grid">
        <div className="kpi-card"><div className="kpi-value">{s.total}</div><div className="kpi-label">Complaints in Scope</div></div>
        <div className="kpi-card kpi-success"><div className="kpi-value">{s.resolution_rate}%</div><div className="kpi-label">Resolution Rate</div></div>
        <div className="kpi-card kpi-info"><div className="kpi-value">{s.avg_qa_score}/100</div><div className="kpi-label">Avg AI QA Score</div></div>
        <div className="kpi-card kpi-danger"><div className="kpi-value">{s.fake_flagged}</div><div className="kpi-label">Fake Flagged</div></div>
        <div className="kpi-card kpi-warn"><div className="kpi-value">★ {s.avg_rating}</div><div className="kpi-label">Avg Rating (Reopen: {s.reopen_rate}%)</div></div>
      </section>

      {/* State-wise & District-wise Grievance Breakdown */}
      <div className="two-col-grid" style={{ marginBottom: "1.25rem" }}>
        <div className="card">
          <h3>State / UT Grievance Volume</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: ".55rem", marginTop: ".75rem" }}>
            {Object.entries(data.by_state || {}).map(([st, cnt]) => (
              <div key={st}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: ".88rem" }}><strong>{st}</strong><strong>{cnt} ticket(s)</strong></div>
                <div className="meter-bar"><div className="meter-fill" style={{ width: `${Math.min(100, (cnt / Math.max(1, s.total)) * 100)}%` }} /></div>
              </div>
            ))}
          </div>
        </div>
        <div className="card">
          <h3>District-Wise Grievance Breakdown</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: ".55rem", marginTop: ".75rem" }}>
            {Object.entries(data.by_district || {}).map(([dist, cnt]) => (
              <div key={dist}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: ".88rem" }}><strong>{dist}</strong><strong>{cnt} ticket(s)</strong></div>
                <div className="meter-bar"><div className="meter-fill" style={{ width: `${Math.min(100, (cnt / Math.max(1, s.total)) * 100)}%` }} /></div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: "1.25rem" }}>
        <h3>Proactive SLA Breach Risk Watchlist</h3>
        <div className="table-wrap" style={{ marginTop: ".75rem" }}>
          <table className="data-table">
            <thead><tr><th>Ticket</th><th>Department</th><th>Priority</th><th>Elapsed</th><th>Risk</th><th>Recommendation</th></tr></thead>
            <tbody>
              {(data.sla_risks || []).map((r) => (
                <tr key={r.ticket_id}>
                  <td><Link href={`/track?ticket_id=${r.ticket_id}`} className="ticket-link">{r.ticket_id}</Link></td>
                  <td>{r.department}</td>
                  <td><span className={`badge badge-${r.priority.toLowerCase()}`}>{r.priority}</span></td>
                  <td><strong>{r.elapsed_pct}%</strong></td>
                  <td><span className="badge badge-risk-high">{r.risk_score}/100</span></td>
                  <td className="small">{r.recommendation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="two-col-grid">
        <div className="card">
          <h3>30-Day Complaint Volume Forecast (Scikit-learn)</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: ".65rem", marginTop: ".85rem" }}>
            {(data.forecast?.categories || []).map((c) => (
              <div key={c.category}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: ".86rem" }}>
                  <strong>{c.category}</strong>
                  <span>Week +4: <strong>{c.week_4_projected}/wk</strong> ({c.trend_pct >= 0 ? "+" : ""}{c.trend_pct}%)</span>
                </div>
                <div className="meter-bar"><div className="meter-fill" style={{ width: `${Math.min(100, c.week_4_projected * 2.2)}%` }} /></div>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h3>Trained Scikit-learn ML Models (8 Departments)</h3>
          <div className="table-wrap" style={{ marginTop: ".75rem" }}>
            <table className="data-table">
              <thead><tr><th>Model</th><th>Accuracy</th><th>Macro F1</th></tr></thead>
              <tbody>
                {Object.entries(data.ml_models || {}).map(([name, m]) => (
                  <tr key={name}>
                    <td><strong>{name.replace(/_/g, " ").toUpperCase()}</strong><div className="small muted">{m.algorithm} ({m.classes} classes)</div></td>
                    <td><span className="badge badge-risk-low">{m.accuracy}%</span></td>
                    <td><span className="badge badge-risk-low">{m.macro_f1}%</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </>
  );
}
