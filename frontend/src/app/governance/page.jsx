"use client";
import { useEffect, useState, useCallback } from "react";
import { Building2, UserPlus, Pencil, Trash2, ShieldAlert, KeyRound, CheckCircle2 } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export default function GovernancePage() {
  const { user } = useAuth();
  const [gov, setGov] = useState(null);
  const [regional, setRegional] = useState(null);
  const [regionFilter, setRegionFilter] = useState("All");
  const [officers, setOfficers] = useState([]);
  const [officerMeta, setOfficerMeta] = useState({ total_count: 0, matched_count: 0 });
  const [offFilter, setOffFilter] = useState({ q: "", state_ut: "", district: "", department: "", role: "" });
  const [depts, setDepts] = useState([]);
  const [deptDetails, setDeptDetails] = useState([]);
  const [hierarchy, setHierarchy] = useState(null);

  const [newOff, setNewOff] = useState({ full_name: "", email: "", role: "officer", department: "", state_ut: "Punjab", district: "Amritsar", password: "officer123" });
  const [newDept, setNewDept] = useState({ name: "", code: "", zonal_office: "", officer: "", email: "", base_sla_hours: 48 });
  const [editingOfficer, setEditingOfficer] = useState(null);
  const [editForm, setEditForm] = useState({ full_name: "", role: "officer", department: "", state_ut: "Punjab", district: "Amritsar", password: "" });

  const loadAll = useCallback(async () => {
    const govRes = await fetch("/api/governance");
    if (govRes.ok) setGov(await govRes.json());
    const regRes = await fetch("/api/governance/regional");
    if (regRes.ok) setRegional(await regRes.json());
    const hRes = await fetch("/api/india-hierarchy");
    if (hRes.ok) setHierarchy(await hRes.json());

    if (user?.role === "admin") {
      const params = new URLSearchParams({ limit: "60" });
      Object.entries(offFilter).forEach(([k, v]) => { if (v) params.set(k, v); });
      const offRes = await fetch("/api/admin/officers?" + params.toString(), { credentials: "include" });
      if (offRes.ok) {
        const d = await offRes.json();
        setOfficers(d.officers || []);
        setOfficerMeta({ total_count: d.total_count || 0, matched_count: d.matched_count || 0 });
        setDepts(d.departments || []);
        setDeptDetails(d.department_details || []);
        if (d.departments?.length) {
          setNewOff((prev) => ({ ...prev, department: prev.department || d.departments[0] }));
        }
      }
    }
  }, [user, offFilter]);

  useEffect(() => { loadAll(); }, [loadAll]);

  const createOfficer = async (e) => {
    e.preventDefault();
    const res = await fetch("/api/admin/officers", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify(newOff),
    });
    const d = await res.json();
    alert(d.message || d.error);
    if (res.ok) {
      setNewOff({ full_name: "", email: "", role: "officer", department: depts[0] || "", state_ut: "Punjab", district: "Amritsar", password: "officer123" });
      loadAll();
    }
  };

  const openEditOfficer = (o) => {
    setEditingOfficer(o);
    const st = o.state_ut || "Punjab";
    setEditForm({
      full_name: o.full_name,
      role: o.role,
      department: o.department || depts[0] || "",
      state_ut: st,
      district: o.district || hierarchy?.regions?.[st]?.districts?.[0] || "",
      password: "",
    });
  };

  const saveEditOfficer = async (e) => {
    e.preventDefault();
    const res = await fetch(`/api/admin/officers/${editingOfficer.id}`, {
      method: "PATCH", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify(editForm),
    });
    const d = await res.json();
    alert(d.message || d.error);
    if (res.ok) { setEditingOfficer(null); loadAll(); }
  };

  const toggleOfficerActive = async (o) => {
    const res = await fetch(`/api/admin/officers/${o.id}`, {
      method: "PATCH", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify({ is_active: !o.is_active }),
    });
    const d = await res.json();
    if (!res.ok) alert(d.error || "Action failed.");
    loadAll();
  };

  const deleteOfficer = async (o) => {
    if (!confirm(`Permanently remove account for "${o.full_name}" (${o.email})?`)) return;
    const res = await fetch(`/api/admin/officers/${o.id}`, { method: "DELETE", credentials: "include" });
    const d = await res.json();
    alert(d.message || d.error);
    if (res.ok) loadAll();
  };

  const createDepartment = async (e) => {
    e.preventDefault();
    const res = await fetch("/api/admin/departments", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify(newDept),
    });
    const d = await res.json();
    alert(d.message || d.error);
    if (res.ok) {
      setNewDept({ name: "", code: "", zonal_office: "", officer: "", email: "", base_sla_hours: 48 });
      loadAll();
    }
  };

  const editDepartment = async (dept) => {
    const officer = prompt(`Update Head Officer for ${dept.name}:`, dept.officer);
    if (officer === null) return;
    const sla = prompt(`Update Base SLA Hours for ${dept.name}:`, dept.base_sla_hours);
    if (sla === null) return;
    const res = await fetch(`/api/admin/departments/${dept.id}`, {
      method: "PATCH", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify({ officer, base_sla_hours: parseInt(sla, 10) || dept.base_sla_hours }),
    });
    const d = await res.json();
    alert(d.message || d.error);
    if (res.ok) loadAll();
  };

  const deleteDepartment = async (dept) => {
    if (!confirm(`Delete department "${dept.name}"? (Blocked if open tickets exist)`)) return;
    const res = await fetch(`/api/admin/departments/${dept.id}`, { method: "DELETE", credentials: "include" });
    const d = await res.json();
    alert(d.message || d.error);
    if (res.ok) loadAll();
  };

  if (!gov) return <div className="card">Loading Governance Scorecard...</div>;

  return (
    <>
      <div className="page-header">
        <h1>Department Governance Scorecard &amp; Admin Control</h1>
        <p className="muted">Public accountability ranking every municipal department by Resolution Rate, SLA Compliance, AI QA Score, and Citizen Satisfaction.</p>
      </div>

      {/* Leaderboard */}
      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <h3 style={{ marginBottom: ".85rem" }}>Live Municipal Department Leaderboard ({gov.leaderboard.length} Departments)</h3>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>Rank</th><th>Department &amp; Head</th><th>Resolved</th><th>Resolution %</th><th>SLA %</th><th>AI QA</th><th>Rating</th><th>Score</th><th>Grade</th></tr></thead>
            <tbody>
              {gov.leaderboard.map((d) => (
                <tr key={d.department}>
                  <td><strong>#{d.rank}</strong></td>
                  <td><strong>{d.department}</strong><div className="small muted">{d.officer}</div></td>
                  <td>{d.resolved} / {d.total}</td>
                  <td><strong>{d.resolution_rate}%</strong><div className="meter-bar"><div className="meter-fill" style={{ width: `${d.resolution_rate}%` }} /></div></td>
                  <td><strong>{d.sla_compliance}%</strong></td>
                  <td>{d.avg_qa_score}/100</td>
                  <td>★ {d.avg_rating}</td>
                  <td><strong>{d.governance_score}/100</strong></td>
                  <td><span className={`grade-badge grade-${d.grade.toLowerCase().replace("+", "-plus")}`}>{d.grade}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      
      {/* National Federal Hierarchy: 28 States + 8 Union Territories */}
      {regional && (
        <div className="card" style={{ marginBottom: "1.5rem", borderTop: "4px solid #FF9933" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: ".75rem", marginBottom: "1rem" }}>
            <div>
              <h3>National Federal Hierarchy — {regional.total_states} States &amp; {regional.total_uts} Union Territories</h3>
              <p className="muted small">Covering ~{regional.total_districts_india} districts nationwide with equal constitutional grievance rights for every State and Union Territory citizen.</p>
            </div>
            <div style={{ display: "flex", gap: ".35rem" }}>
              {["All", "State", "Union Territory"].map((tab) => (
                <button key={tab} className={`btn btn-sm ${regionFilter === tab ? "btn-primary" : "btn-secondary"}`} onClick={() => setRegionFilter(tab)}>
                  {tab === "All" ? `All (${regional.total_states + regional.total_uts})` : tab === "State" ? `States (${regional.total_states})` : `Union Territories (${regional.total_uts})`}
                </button>
              ))}
            </div>
          </div>
          <div className="table-wrap" style={{ maxHeight: 390, overflowY: "auto" }}>
            <table className="data-table">
              <thead><tr><th>State / Union Territory</th><th>Type</th><th>Capital</th><th>Districts</th><th>Population (M)</th><th>Active Queries</th><th>Resolution %</th></tr></thead>
              <tbody>
                {regional.regions
                  .filter((r) => regionFilter === "All" || r.type === regionFilter)
                  .map((r) => (
                    <tr key={r.state_ut}>
                      <td><strong>{r.state_ut}</strong> <span className="mono small muted">({r.code})</span></td>
                      <td><span className={`badge ${r.type === "Union Territory" ? "badge-medium" : "badge-risk-low"}`}>{r.type}</span></td>
                      <td className="small">{r.capital}</td>
                      <td><strong>{r.total_districts}</strong></td>
                      <td>{r.population_millions}M</td>
                      <td>
                        <strong>{r.total_complaints}</strong>
                        {r.escalated > 0 && <span className="small text-danger"> ({r.escalated} escalated)</span>}
                      </td>
                      <td><strong>{r.resolution_rate}%</strong></td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {user?.role === "admin" && (
        <>
          {/* Section A: Officer Management & Provisioning */}
          <div className="two-col-grid" style={{ marginBottom: "1.5rem" }}>
            <div className="card">
              <h3 style={{ marginBottom: ".35rem" }}>Manage Officers &amp; Administrators <span className="badge badge-medium" style={{ marginLeft: 6 }}>{officerMeta.total_count.toLocaleString()} Total Nationwide</span></h3>
              <p className="muted small" style={{ marginBottom: ".75rem" }}>Showing {officers.length} of {officerMeta.matched_count.toLocaleString()} matching accounts. Filter by State/UT, District, or Department below.</p>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(135px, 1fr))", gap: ".45rem", marginBottom: ".85rem" }}>
                <input type="text" placeholder="Search name/email..." value={offFilter.q} onChange={(e) => setOffFilter({ ...offFilter, q: e.target.value })} />
                <select value={offFilter.state_ut} onChange={(e) => setOffFilter({ ...offFilter, state_ut: e.target.value, district: "" })}>
                  <option value="">All States &amp; UTs</option>
                  <optgroup label="28 States">{(hierarchy?.states || []).map((s) => <option key={s} value={s}>{s}</option>)}</optgroup>
                  <optgroup label="8 Union Territories">{(hierarchy?.union_territories || []).map((u) => <option key={u} value={u}>{u} (UT)</option>)}</optgroup>
                </select>
                <select value={offFilter.district} onChange={(e) => setOffFilter({ ...offFilter, district: e.target.value })} disabled={!offFilter.state_ut}>
                  <option value="">{offFilter.state_ut ? "All Districts" : "Pick State First"}</option>
                  {(hierarchy?.regions?.[offFilter.state_ut]?.districts || []).map((d) => <option key={d} value={d}>{d}</option>)}
                </select>
                <select value={offFilter.department} onChange={(e) => setOffFilter({ ...offFilter, department: e.target.value })}>
                  <option value="">All 8 Departments</option>
                  {depts.map((d) => <option key={d} value={d}>{d}</option>)}
                </select>
              </div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead><tr><th>Officer &amp; Email</th><th>Role / Status</th><th>Department &amp; District Jurisdiction</th><th>Admin Controls</th></tr></thead>
                  <tbody>
                    {officers.map((o) => (
                      <tr key={o.id} style={{ opacity: o.is_active ? 1 : 0.6 }}>
                        <td>
                          <strong>{o.full_name}</strong>
                          <div className="mono small muted">{o.email}</div>
                        </td>
                        <td>
                          <span className={`role-tag role-tag-${o.role}`}>{o.role}</span>
                          <div className="small" style={{ marginTop: 4 }}>
                            {o.is_active ? <span className="text-success">Active</span> : <span className="text-danger">Suspended</span>}
                          </div>
                        </td>
                        <td>
                          <strong>{o.department || (o.role === "state_admin" ? "All State Departments" : "All India (National)")}</strong>
                          <div className="small muted">
                            {o.role === "admin" ? "All 28 States & 8 UTs" : o.role === "state_admin" ? `State/UT: ${o.state_ut || "N/A"}` : `District: ${o.district || "Unassigned"}, ${o.state_ut || "India"}`}
                          </div>
                        </td>
                        <td>
                          <div style={{ display: "flex", gap: ".35rem", flexWrap: "wrap" }}>
                            <button className="btn btn-sm btn-secondary" onClick={() => openEditOfficer(o)} title="Edit / Transfer Dept"><Pencil size={13} /> Edit / Transfer</button>
                            {o.id !== user.id && (
                              <>
                                <button className="btn btn-sm" style={{ background: o.is_active ? "#f59e0b" : "#10b981", color: "#fff" }} onClick={() => toggleOfficerActive(o)}>
                                  {o.is_active ? <><ShieldAlert size={13} /> Suspend</> : <><CheckCircle2 size={13} /> Activate</>}
                                </button>
                                <button className="btn btn-sm" style={{ background: "#ef4444", color: "#fff" }} onClick={() => deleteOfficer(o)} title="Delete Account"><Trash2 size={13} /></button>
                              </>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="card">
              <h3 style={{ display: "flex", alignItems: "center", gap: ".45rem" }}><UserPlus size={18} style={{ color: "var(--primary)" }} /> Provision New Officer</h3>
              <p className="muted small">Assign to any existing or newly created department.</p>
              <form onSubmit={createOfficer} style={{ marginTop: ".85rem" }}>
                <div className="form-group"><label>Full Name *</label><input type="text" value={newOff.full_name} onChange={(e) => setNewOff({ ...newOff, full_name: e.target.value })} placeholder="e.g. Er. Neha Kapoor" required /></div>
                <div className="form-group"><label>Official Email *</label><input type="email" value={newOff.email} onChange={(e) => setNewOff({ ...newOff, email: e.target.value })} placeholder="neha.dept@gov.in" required /></div>
                <div className="form-row">
                  <div className="form-group">
                    <label>Role *</label>
                    <select value={newOff.role} onChange={(e) => setNewOff({ ...newOff, role: e.target.value })}>
                      <option value="officer">District Department Officer</option>
                      <option value="state_admin">State / UT Nodal Admin</option>
                      <option value="admin">National Chief Admin</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label>Initial Password *</label>
                    <input type="text" value={newOff.password} onChange={(e) => setNewOff({ ...newOff, password: e.target.value })} required />
                  </div>
                </div>
                {newOff.role === "officer" && (
                  <div className="form-group">
                    <label>Department * (Dynamic List)</label>
                    <select value={newOff.department} onChange={(e) => setNewOff({ ...newOff, department: e.target.value })} required>
                      {depts.map((d) => <option key={d} value={d}>{d}</option>)}
                    </select>
                  </div>
                )}
                                {newOff.role !== "admin" && (
                  <div className="form-row">
                    <div className="form-group">
                      <label>State / Union Territory *</label>
                      <select value={newOff.state_ut} onChange={(e) => {
                        const st = e.target.value;
                        setNewOff({ ...newOff, state_ut: st, district: hierarchy?.regions?.[st]?.districts?.[0] || "" });
                      }}>
                        <optgroup label="28 States">{(hierarchy?.states || ["Punjab"]).map((s) => <option key={s} value={s}>{s}</option>)}</optgroup>
                        <optgroup label="8 Union Territories">{(hierarchy?.union_territories || ["Delhi (NCT)"]).map((u) => <option key={u} value={u}>{u} (UT)</option>)}</optgroup>
                      </select>
                    </div>
                    {newOff.role === "officer" && (
                      <div className="form-group">
                        <label>District *</label>
                        <select value={newOff.district} onChange={(e) => setNewOff({ ...newOff, district: e.target.value })}>
                          {(hierarchy?.regions?.[newOff.state_ut]?.districts || ["Amritsar"]).map((d) => <option key={d} value={d}>{d}</option>)}
                        </select>
                      </div>
                    )}
                  </div>
                )}
                <button type="submit" className="btn btn-primary btn-full">Create Account</button>
              </form>
            </div>
          </div>

          {/* Section B: Dynamic Department Management */}
          <div className="two-col-grid">
            <div className="card">
              <h3 style={{ display: "flex", alignItems: "center", gap: ".45rem", marginBottom: ".75rem" }}><Building2 size={18} style={{ color: "var(--primary)" }} /> Active Municipal Departments</h3>
              <div className="table-wrap">
                <table className="data-table">
                  <thead><tr><th>Code</th><th>Department &amp; Zonal Office</th><th>Head Officer</th><th>Base SLA</th><th>Controls</th></tr></thead>
                  <tbody>
                    {deptDetails.map((dept) => (
                      <tr key={dept.id}>
                        <td className="mono"><strong>{dept.code}</strong></td>
                        <td><strong>{dept.name}</strong><div className="small muted">{dept.zonal_office}</div></td>
                        <td>{dept.officer}<div className="small muted">{dept.email}</div></td>
                        <td><strong>{dept.base_sla_hours}h</strong></td>
                        <td>
                          <div style={{ display: "flex", gap: ".35rem" }}>
                            <button className="btn btn-sm btn-secondary" onClick={() => editDepartment(dept)}><Pencil size={13} /> Edit</button>
                            <button className="btn btn-sm" style={{ background: "#ef4444", color: "#fff" }} onClick={() => deleteDepartment(dept)}><Trash2 size={13} /></button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="card">
              <h3 style={{ display: "flex", alignItems: "center", gap: ".45rem" }}><Building2 size={18} style={{ color: "var(--primary)" }} /> Create New Department</h3>
              <p className="muted small">Immediately adds the department to the Governance Scorecard, Officer Provisioning dropdown, and Ticket Reassignment menu.</p>
              <form onSubmit={createDepartment} style={{ marginTop: ".85rem" }}>
                <div className="form-group"><label>Department Name *</label><input type="text" value={newDept.name} onChange={(e) => setNewDept({ ...newDept, name: e.target.value })} placeholder="e.g. Parks & Urban Forestry" required /></div>
                <div className="form-row">
                  <div className="form-group"><label>Short Code</label><input type="text" value={newDept.code} onChange={(e) => setNewDept({ ...newDept, code: e.target.value })} placeholder="e.g. PUF" maxLength={6} /></div>
                  <div className="form-group"><label>Base SLA (Hours) *</label><input type="text" value={newDept.base_sla_hours} onChange={(e) => setNewDept({ ...newDept, base_sla_hours: e.target.value })} required /></div>
                </div>
                <div className="form-group"><label>Zonal Office / Directorate</label><input type="text" value={newDept.zonal_office} onChange={(e) => setNewDept({ ...newDept, zonal_office: e.target.value })} placeholder="e.g. Horticulture & Parks Wing" /></div>
                <div className="form-group"><label>Head Officer Name</label><input type="text" value={newDept.officer} onChange={(e) => setNewDept({ ...newDept, officer: e.target.value })} placeholder="e.g. Sh. Amanpreet Singh" /></div>
                <div className="form-group"><label>Official Dept Email</label><input type="email" value={newDept.email} onChange={(e) => setNewDept({ ...newDept, email: e.target.value })} placeholder="parks@gov.in" /></div>
                <button type="submit" className="btn btn-primary btn-full">Create New Department</button>
              </form>
            </div>
          </div>
        </>
      )}

      {/* Edit / Transfer Officer Modal */}
      {editingOfficer && (
        <div className="card" style={{ position: "fixed", top: "50%", left: "50%", transform: "translate(-50%,-50%)", width: 460, maxWidth: "92vw", zIndex: 1100, border: "2px solid var(--primary)", boxShadow: "var(--shadow-lg)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: ".85rem" }}>
            <h3 style={{ display: "flex", alignItems: "center", gap: 6 }}><KeyRound size={17} /> Edit / Transfer Officer</h3>
            <button onClick={() => setEditingOfficer(null)} style={{ background: "none", border: "none", fontSize: "1.4rem", cursor: "pointer", color: "var(--text)" }}>&times;</button>
          </div>
          <form onSubmit={saveEditOfficer}>
            <div className="form-group"><label>Full Name *</label><input type="text" value={editForm.full_name} onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })} required /></div>
            <div className="form-group">
              <label>Role *</label>
              <select value={editForm.role} onChange={(e) => setEditForm({ ...editForm, role: e.target.value })}>
                <option value="officer">Department Officer</option>
                <option value="admin">Chief Administrator</option>
              </select>
            </div>
            {editForm.role === "officer" && (
              <div className="form-group">
                <label>Transfer to Department *</label>
                <select value={editForm.department} onChange={(e) => setEditForm({ ...editForm, department: e.target.value })} required>
                  {depts.map((d) => <option key={d} value={d}>{d}</option>)}
                </select>
              </div>
            )}
                        {editForm.role !== "admin" && (
              <div className="form-row">
                <div className="form-group">
                  <label>Transfer State / UT *</label>
                  <select value={editForm.state_ut} onChange={(e) => {
                    const st = e.target.value;
                    setEditForm({ ...editForm, state_ut: st, district: hierarchy?.regions?.[st]?.districts?.[0] || "" });
                  }}>
                    <optgroup label="28 States">{(hierarchy?.states || ["Punjab"]).map((s) => <option key={s} value={s}>{s}</option>)}</optgroup>
                    <optgroup label="8 Union Territories">{(hierarchy?.union_territories || ["Delhi (NCT)"]).map((u) => <option key={u} value={u}>{u} (UT)</option>)}</optgroup>
                  </select>
                </div>
                {editForm.role === "officer" && (
                  <div className="form-group">
                    <label>Transfer District *</label>
                    <select value={editForm.district} onChange={(e) => setEditForm({ ...editForm, district: e.target.value })}>
                      {(hierarchy?.regions?.[editForm.state_ut]?.districts || ["Amritsar"]).map((d) => <option key={d} value={d}>{d}</option>)}
                    </select>
                  </div>
                )}
              </div>
            )}
            <div className="form-group"><label>Reset Password (leave blank to keep current)</label><input type="text" value={editForm.password} onChange={(e) => setEditForm({ ...editForm, password: e.target.value })} placeholder="Optional new password (min 6 chars)" /></div>
            <button type="submit" className="btn btn-primary btn-full">Save Changes</button>
          </form>
        </div>
      )}
    </>
  );
}
