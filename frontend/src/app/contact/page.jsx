"use client";
import { useEffect, useState, useCallback } from "react";
import { AlertTriangle, CheckCircle2, Mail, PhoneCall, ShieldAlert, Send, Clock, MapPin } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const CATEGORIES = [
  "Corruption / Bribery / Officer Misconduct",
  "False Ticket Closure / Fake QA Photo",
  "System Flaw / Technical Bug",
  "Wrong AI Routing / Department Mismatch",
  "General Citizen Support & Inquiry",
];

export default function ContactPage() {
  const { user } = useAuth();
  const [hierarchy, setHierarchy] = useState(null);
  const [form, setForm] = useState({
    reporter_name: "",
    reporter_email: "",
    reporter_phone: "",
    category: CATEGORIES[0],
    target_level: "national_admin",
    state_ut: "Punjab",
    district: "Ludhiana",
    related_ticket_id: "",
    subject: "",
    details: "",
    is_anonymous: false,
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [inbox, setInbox] = useState([]);

  useEffect(() => {
    fetch("/api/india-hierarchy").then((r) => r.json()).then(setHierarchy).catch(() => {});
  }, []);

  useEffect(() => {
    if (user) {
      setForm((f) => ({
        ...f,
        reporter_name: f.reporter_name || user.full_name || "",
        reporter_email: f.reporter_email || user.email || "",
        reporter_phone: f.reporter_phone || user.phone || "",
        state_ut: user.state_ut || f.state_ut,
        district: user.district || f.district,
      }));
    }
  }, [user]);

  const loadInbox = useCallback(async () => {
    if (user && (user.role === "admin" || user.role === "state_admin")) {
      const res = await fetch("/api/vigilance", { credentials: "include" });
      if (res.ok) {
        const d = await res.json();
        setInbox(d.tickets || []);
      }
    }
  }, [user]);

  useEffect(() => { loadInbox(); }, [loadInbox]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setResult(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/vigilance", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(form),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || "Could not submit your ticket.");
        return;
      }
      setResult(data);
      setForm((f) => ({ ...f, related_ticket_id: "", subject: "", details: "" }));
      loadInbox();
    } catch {
      setError("Could not reach the server. Confirm Flask backend is running on port 5000.");
    } finally {
      setSubmitting(false);
    }
  };

  const updateVigilance = async (vigId, status) => {
    const admin_response = prompt(`Enter official action / response for ${vigId} (${status}):`, "");
    if (admin_response === null) return;
    const res = await fetch(`/api/vigilance/${vigId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ status, admin_response }),
    });
    if (res.ok) loadInbox();
    else alert("Failed to update vigilance ticket.");
  };

  return (
    <>
      <div className="page-header">
        <h1>Contact Us, Citizen Support &amp; Vigilance Escalation Desk</h1>
        <p className="muted">
          Report corruption, officer misconduct, false ticket closures, or technical flaws in our portal directly to your <strong>State/UT Nodal Admin</strong> or the <strong>National Chief Administrator</strong>.
        </p>
      </div>

      <div className="two-col-grid" style={{ marginBottom: "1.5rem" }}>
        {/* Direct Vigilance & System Flaw Ticket Form */}
        <div className="card" style={{ borderTop: "4px solid #ef4444" }}>
          <h2 style={{ display: "flex", alignItems: "center", gap: ".5rem", marginBottom: ".35rem" }}>
            <ShieldAlert size={20} style={{ color: "#ef4444" }} /> Generate Direct Admin / Vigilance Ticket
          </h2>
          <p className="muted small" style={{ marginBottom: "1rem" }}>
            Bypasses local district queues and delivers your report directly to State/UT or National leadership.
          </p>

          {error && (
            <div className="auth-alert auth-alert-danger" role="alert">
              <AlertTriangle size={18} style={{ flexShrink: 0 }} />
              <div>{error}</div>
            </div>
          )}

          {result && (
            <div className="auth-alert auth-alert-success" role="status">
              <CheckCircle2 size={18} style={{ flexShrink: 0 }} />
              <div>
                <strong>{result.vigilance_id} Created!</strong> {result.message}
              </div>
            </div>
          )}

          <form onSubmit={handleSubmit}>
            <div className="form-row">
              <div className="form-group">
                <label>Report Category *</label>
                <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                  {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label>Escalate Directly To *</label>
                <select value={form.target_level} onChange={(e) => setForm({ ...form, target_level: e.target.value })}>
                  <option value="national_admin">National Chief Admin (New Delhi)</option>
                  <option value="state_admin">State / UT Nodal Admin</option>
                </select>
              </div>
            </div>

            {form.target_level === "state_admin" && (
              <div className="form-row">
                <div className="form-group">
                  <label>Select State / Union Territory *</label>
                  <select
                    value={form.state_ut}
                    onChange={(e) => {
                      const st = e.target.value;
                      setForm({ ...form, state_ut: st, district: hierarchy?.regions?.[st]?.districts?.[0] || "" });
                    }}
                  >
                    <optgroup label="28 States">{(hierarchy?.states || ["Punjab"]).map((s) => <option key={s} value={s}>{s}</option>)}</optgroup>
                    <optgroup label="8 Union Territories">{(hierarchy?.union_territories || ["Delhi (NCT)"]).map((u) => <option key={u} value={u}>{u} (UT)</option>)}</optgroup>
                  </select>
                </div>
                <div className="form-group">
                  <label>Related District (Optional)</label>
                  <select value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })}>
                    {(hierarchy?.regions?.[form.state_ut]?.districts || ["Ludhiana"]).map((d) => <option key={d} value={d}>{d}</option>)}
                  </select>
                </div>
              </div>
            )}

            <div className="form-group" style={{ display: "flex", alignItems: "center", gap: ".55rem" }}>
              <input
                id="anon_check"
                type="checkbox"
                checked={form.is_anonymous}
                onChange={(e) => setForm({ ...form, is_anonymous: e.target.checked })}
                style={{ width: "auto" }}
              />
              <label htmlFor="anon_check" style={{ margin: 0, fontWeight: 600 }}>
                Submit as Anonymous Whistleblower (hides your name from reports)
              </label>
            </div>

            <div className="form-row">
              {!form.is_anonymous && (
                <div className="form-group">
                  <label>Your Full Name *</label>
                  <input type="text" value={form.reporter_name} onChange={(e) => setForm({ ...form, reporter_name: e.target.value })} placeholder="e.g. Ankit Singh" required />
                </div>
              )}
              <div className="form-group">
                <label>Contact Email (for status updates) *</label>
                <input type="email" value={form.reporter_email} onChange={(e) => setForm({ ...form, reporter_email: e.target.value })} placeholder="you@example.com" required />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Phone Number (Optional)</label>
                <input type="text" value={form.reporter_phone} onChange={(e) => setForm({ ...form, reporter_phone: e.target.value })} placeholder="+91-98XXXXXXXX" />
              </div>
              <div className="form-group">
                <label>Related Grievance Ticket ID (Optional)</label>
                <input type="text" value={form.related_ticket_id} onChange={(e) => setForm({ ...form, related_ticket_id: e.target.value })} placeholder="e.g. GRV-2026-1001" />
              </div>
            </div>

            <div className="form-group">
              <label>Subject *</label>
              <input type="text" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} placeholder="e.g. Officer demanded bribe or closed ticket without repair" required />
            </div>

            <div className="form-group">
              <label>Detailed Description / Evidence Notes *</label>
              <textarea rows={4} value={form.details} onChange={(e) => setForm({ ...form, details: e.target.value })} placeholder="Describe the system flaw, corruption incident, dates, officer name, or ticket ID..." required />
            </div>

            <button type="submit" disabled={submitting} className="btn btn-primary btn-full">
              <Send size={15} /> {submitting ? "Routing to Admin..." : "Submit Direct Admin / Vigilance Ticket"}
            </button>
          </form>
        </div>

        {/* Customer Support & Official Channels */}
        <div className="side-panel">
          <div className="card" style={{ marginBottom: "1rem" }}>
            <h3 style={{ marginBottom: ".75rem" }}>24×7 National Citizen Support</h3>
            <div style={{ display: "flex", flexDirection: "column", gap: ".85rem" }}>
              <div className="info-box" style={{ display: "flex", gap: ".75rem", alignItems: "flex-start" }}>
                <PhoneCall size={18} style={{ color: "var(--primary)", flexShrink: 0, marginTop: 2 }} />
                <div>
                  <strong>Toll-Free Civic Helpline</strong>
                  <div className="mono" style={{ fontSize: "1rem", fontWeight: 700 }}>1800-11-7382 (SEVA)</div>
                  <div className="small muted">Available 24×7 in English, Hindi &amp; regional languages.</div>
                </div>
              </div>
              <div className="info-box" style={{ display: "flex", gap: ".75rem", alignItems: "flex-start" }}>
                <Mail size={18} style={{ color: "var(--primary)", flexShrink: 0, marginTop: 2 }} />
                <div>
                  <strong>Official Email Desks</strong>
                  <div className="small">Support: <strong className="mono">support@smartgrievance.gov.in</strong></div>
                  <div className="small">Vigilance: <strong className="mono">vigilance@smartgrievance.gov.in</strong></div>
                </div>
              </div>
              <div className="info-box" style={{ display: "flex", gap: ".75rem", alignItems: "flex-start" }}>
                <MapPin size={18} style={{ color: "var(--primary)", flexShrink: 0, marginTop: 2 }} />
                <div>
                  <strong>National Grievance Secretariat</strong>
                  <div className="small muted">Directorate of Digital Civic Governance, Sansad Marg, New Delhi — 110001</div>
                </div>
              </div>
              <div className="info-box" style={{ display: "flex", gap: ".75rem", alignItems: "flex-start" }}>
                <Clock size={18} style={{ color: "var(--primary)", flexShrink: 0, marginTop: 2 }} />
                <div>
                  <strong>Vigilance Response SLA</strong>
                  <div className="small muted">Corruption &amp; misconduct reports are acknowledged within <strong>6 hours</strong> and audited directly by State/National Admins.</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Live Vigilance Inbox for State/UT Admin & National Chief Admin */}
      {user && (user.role === "admin" || user.role === "state_admin") && (
        <div className="card">
          <h3 style={{ marginBottom: ".35rem" }}>
            {user.role === "admin" ? "National Vigilance & System Feedback Inbox (All India)" : `State/UT Vigilance Inbox (${user.state_ut})`}
          </h3>
          <p className="muted small" style={{ marginBottom: ".9rem" }}>Direct citizen escalations regarding system flaws, corruption, or misconduct.</p>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr><th>Vigilance ID</th><th>Category &amp; Target</th><th>Reporter</th><th>Subject &amp; Details</th><th>Status</th><th>Admin Action</th></tr>
              </thead>
              <tbody>
                {inbox.length === 0 ? (
                  <tr><td colspan="6" className="muted" style={{ textAlign: "center" }}>No vigilance or system flaw reports in your inbox yet.</td></tr>
                ) : (
                  inbox.map((t) => (
                    <tr key={t.vigilance_id}>
                      <td className="mono"><strong>{t.vigilance_id}</strong><div className="small muted">{t.created_at.slice(0, 16)}</div></td>
                      <td>
                        <span className="badge badge-critical">{t.category}</span>
                        <div className="small muted" style={{ marginTop: 4 }}>{t.target_level === "state_admin" ? `State Admin: ${t.state_ut}` : "National Chief Admin"}</div>
                      </td>
                      <td><strong>{t.reporter_name}</strong><div className="small muted">{t.reporter_email}</div></td>
                      <td>
                        <strong>{t.subject}</strong>
                        <div className="small muted">{t.details}</div>
                        {t.related_ticket_id && <div className="small mono">Ref: {t.related_ticket_id}</div>}
                        {t.admin_response && <div className="small text-success" style={{ marginTop: 4 }}>Admin Note: {t.admin_response}</div>}
                      </td>
                      <td><span className="status-pill">{t.status}</span></td>
                      <td>
                        <div className="action-btns">
                          <button className="btn btn-sm btn-secondary" onClick={() => updateVigilance(t.vigilance_id, "Under Investigation")}>Investigate</button>
                          <button className="btn btn-sm btn-primary" onClick={() => updateVigilance(t.vigilance_id, "Resolved")}>Resolve</button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  );
}
