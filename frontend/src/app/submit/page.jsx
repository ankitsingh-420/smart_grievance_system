"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Mic, MapPin, BrainCircuit } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const CHANNELS = ["Citizen Portal", "Mobile Application", "WhatsApp", "24x7 Call Center", "Social Media", "Newspaper Report", "Email", "Manual Registration"];

export default function SubmitPage() {
  const { user, loading } = useAuth();
  const [form, setForm] = useState({
    citizen_name: "", citizen_contact: "", channel: "Citizen Portal",
    state_ut: "Punjab", district: "Amritsar",
    title: "", description: "", location_text: "", latitude: "31.6340", longitude: "74.8723", is_long_term: false,
  });
  const [imageFile, setImageFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [hierarchy, setHierarchy] = useState(null);
  const [voiceLang, setVoiceLang] = useState("en-IN");
  const [voiceStatus, setVoiceStatus] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    fetch("/api/india-hierarchy").then((r) => r.json()).then(setHierarchy).catch(() => {});
  }, []);

  useEffect(() => {
    if (user) {
      setForm((f) => ({ ...f, citizen_name: f.citizen_name || user.full_name, citizen_contact: f.citizen_contact || user.email }));
    }
  }, [user]);

  // Live AI Pre-Analysis debounce
  useEffect(() => {
    if (form.title.length + form.description.length < 12) { setPreview(null); return; }
    const timer = setTimeout(async () => {
      try {
        const res = await fetch("/api/ai/preview", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title: form.title, description: form.description, location_text: form.location_text }),
        });
        const d = await res.json();
        if (d.ready) setPreview(d);
      } catch {}
    }, 350);
    return () => clearTimeout(timer);
  }, [form.title, form.description, form.location_text]);

  const startVoice = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { alert("Voice AI requires Chrome or Edge browser."); return; }
    const rec = new SR();
    rec.lang = voiceLang;
    rec.interimResults = false;
    setVoiceStatus("Listening... speak your complaint clearly.");
    rec.onresult = (ev) => {
      const text = ev.results[0][0].transcript;
      setForm((f) => ({ ...f, description: (f.description ? f.description + " " : "") + text, title: f.title || text.slice(0, 68) }));
      setVoiceStatus("Voice AI transcribed & triggered live ML analysis.");
    };
    rec.onerror = (e) => setVoiceStatus("Voice AI error: " + e.error);
    rec.start();
  };

  const useGps = () => {
    if (!navigator.geolocation) { alert("Geolocation not supported."); return; }
    navigator.geolocation.getCurrentPosition(
      (pos) => setForm((f) => ({ ...f, latitude: pos.coords.latitude.toFixed(6), longitude: pos.coords.longitude.toFixed(6) })),
      () => alert("Could not fetch GPS coordinates.")
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    const fd = new FormData();
    Object.entries(form).forEach(([k, v]) => fd.append(k, String(v)));
    if (imageFile) fd.append("image", imageFile);
    try {
      const res = await fetch("/api/complaints", { method: "POST", credentials: "include", body: fd });
      const data = await res.json();
      if (!res.ok) { alert(data.error || "Submission failed."); return; }
      setResult(data);
      setForm((f) => ({ ...f, title: "", description: "", location_text: "", is_long_term: false }));
      setImageFile(null);
    } finally {
      setSubmitting(false);
    }
  };

  if (!loading && !user) {
    return <div className="card" style={{ textAlign: "center", padding: "2rem" }}><h2>Sign In Required</h2><p className="muted" style={{ margin: ".75rem 0 1.25rem" }}>Please sign in as a Citizen or Admin to lodge a grievance.</p><Link href="/login" className="btn btn-primary">Go to Sign In</Link></div>;
  }

  return (
    <>
      <div className="page-header">
        <h1>Lodge a Civic Grievance (Multi-Channel &amp; Voice AI)</h1>
        <p className="muted">Type or speak in English/Hindi, choose the intake channel, attach GPS &amp; photo evidence, and let our AI classify &amp; verify in real time.</p>
      </div>
      <div className="two-col-grid">
        <form onSubmit={handleSubmit} className="card">
          <div className="form-row">
            <div className="form-group"><label>Full Name *</label><input type="text" value={form.citizen_name} onChange={(e) => setForm({ ...form, citizen_name: e.target.value })} required /></div>
            <div className="form-group"><label>Email or Phone *</label><input type="text" value={form.citizen_contact} onChange={(e) => setForm({ ...form, citizen_contact: e.target.value })} required /></div>
          </div>
          <div className="form-row">
            <div className="form-group">
              <label>Intake Channel</label>
              <select value={form.channel} onChange={(e) => setForm({ ...form, channel: e.target.value })}>
                {CHANNELS.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label>Voice AI Dictation</label>
              <div style={{ display: "flex", gap: ".45rem" }}>
                <select value={voiceLang} onChange={(e) => setVoiceLang(e.target.value)} style={{ width: "auto" }}>
                  <option value="en-IN">English (IN)</option>
                  <option value="hi-IN">Hindi (हिन्दी)</option>
                </select>
                <button type="button" onClick={startVoice} className="btn btn-secondary" style={{ flex: 1 }}><Mic size={15} /> Speak</button>
              </div>
            </div>
          </div>
                    <div className="form-row">
            <div className="form-group">
              <label>State / Union Territory * (28 States + 8 UTs)</label>
              <select
                value={form.state_ut}
                onChange={(e) => {
                  const st = e.target.value;
                  const firstDist = hierarchy?.regions?.[st]?.districts?.[0] || "";
                  setForm({ ...form, state_ut: st, district: firstDist });
                }}
                required
              >
                <optgroup label="28 States of India">
                  {(hierarchy?.states || ["Punjab"]).map((st) => (
                    <option key={st} value={st}>{st} ({hierarchy?.regions?.[st]?.total_districts || ""} Districts)</option>
                  ))}
                </optgroup>
                <optgroup label="8 Union Territories of India">
                  {(hierarchy?.union_territories || ["Delhi (NCT)"]).map((ut) => (
                    <option key={ut} value={ut}>{ut} — UT ({hierarchy?.regions?.[ut]?.total_districts || ""} Districts)</option>
                  ))}
                </optgroup>
              </select>
            </div>
            <div className="form-group">
              <label>District *</label>
              <select value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} required>
                {(hierarchy?.regions?.[form.state_ut]?.districts || ["Amritsar"]).map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="form-group"><label>Complaint Subject *</label><input type="text" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g. Blocked drainage near Ward 12 Primary School" required /></div>
          <div className="form-group">
            <label>Detailed Description *</label>
            <textarea rows={4} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Describe the issue, duration, and any safety hazards..." required />
            {voiceStatus && <div className="small muted" style={{ marginTop: 4 }}>{voiceStatus}</div>}
          </div>
          <div className="form-row">
            <div className="form-group"><label>Location / Ward / Landmark *</label><input type="text" value={form.location_text} onChange={(e) => setForm({ ...form, location_text: e.target.value })} placeholder="e.g. Ward 12 Primary School Road" required /></div>
            <div className="form-group">
              <label>GPS Coordinates</label>
              <div style={{ display: "flex", gap: ".45rem", alignItems: "center" }}>
                <button type="button" onClick={useGps} className="btn btn-sm btn-secondary"><MapPin size={14} /> Use GPS</button>
                <span className="mono small muted">{form.latitude}, {form.longitude}</span>
              </div>
            </div>
          </div>
          <div className="form-group"><label>Before-Work Photo Evidence (Optional)</label><input type="file" accept="image/*" onChange={(e) => setImageFile(e.target.files?.[0] || null)} /></div>
          <div className="form-group" style={{ display: "flex", alignItems: "center", gap: ".55rem" }}>
            <input type="checkbox" checked={form.is_long_term} onChange={(e) => setForm({ ...form, is_long_term: e.target.checked })} style={{ width: "auto" }} />
            <label style={{ margin: 0 }}>Flag as Long-Term Infrastructure Project</label>
          </div>
          <button type="submit" disabled={submitting} className="btn btn-primary btn-full">{submitting ? "Running AI Forensics & Routing..." : "Run AI Verification & Submit Grievance"}</button>
        </form>

        <div className="side-panel">
          <div className="card">
            <h3 style={{ display: "flex", alignItems: "center", gap: ".45rem" }}><BrainCircuit size={18} style={{ color: "var(--primary)" }} /> Live AI Pre-Analysis</h3>
            <p className="muted small">Real-time Scikit-learn ML classification &amp; urgency scoring as you type.</p>
            <div className="live-preview-body">
              {preview ? (
                <>
                  <div><strong>Predicted Department:</strong> {preview.classification.department}</div>
                  <div className="small muted" style={{ marginTop: 4 }}>ML Confidence: {Math.round(preview.classification.confidence * 100)}%</div>
                  <div className="meter-bar"><div className="meter-fill" style={{ width: `${Math.round(preview.classification.confidence * 100)}%` }} /></div>
                  <div style={{ marginTop: 8 }}><strong>Zonal Office:</strong> {preview.classification.zonal_office}</div>
                  <div style={{ marginTop: 6 }}><strong>Priority:</strong> <span className={`badge badge-${preview.sentiment.priority.toLowerCase()}`}>{preview.sentiment.priority} ({preview.sentiment.priority_score}/100)</span></div>
                  <div style={{ marginTop: 4 }}><strong>Estimated SLA:</strong> {preview.classification.sla_hours} hours</div>
                </>
              ) : <div className="muted">Keep typing or speak to activate live AI analysis...</div>}
            </div>
          </div>
        </div>
      </div>

      {result && (
        <div className="card result-card">
          <h2>Grievance Registered: <span className="mono">{result.ticket.ticket_id}</span></h2>
          <div className="info-grid" style={{ margin: "1rem 0" }}>
            <div className="info-box"><div className="small muted">Department</div><strong>{result.ticket.department}</strong></div>
            <div className="info-box"><div className="small muted">Assigned Officer</div><strong>{result.ticket.assigned_officer}</strong></div>
            <div className="info-box"><div className="small muted">Priority &amp; SLA</div><strong>{result.ticket.priority} ({result.ticket.sla_hours}h)</strong></div>
            <div className="info-box"><div className="small muted">AI Trust Score</div><strong>{result.ai_report.authenticity.authenticity_score}/100 ({result.ai_report.authenticity.fake_risk_level})</strong></div>
          </div>
          {result.ai_report.duplicate.is_duplicate && <div className="alert-warn">Possible Duplicate ({result.ai_report.duplicate.duplicate_score}% match with {result.ai_report.duplicate.duplicate_of})</div>}
          <div style={{ marginTop: "1rem", display: "flex", gap: ".75rem" }}>
            <Link href={`/track?ticket_id=${result.ticket.ticket_id}`} className="btn btn-primary">Track Live Timeline</Link>
            <Link href="/my-grievances" className="btn btn-secondary">My Grievances</Link>
          </div>
        </div>
      )}
    </>
  );
}
