"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertTriangle, Eye, EyeOff, KeyRound, LogIn } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export default function LoginPage() {
  const router = useRouter();
  const { setUser } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [stateAdmins, setStateAdmins] = useState([]);
  const [selectedStateEmail, setSelectedStateEmail] = useState("punjab.admin@gov.in");

  useEffect(() => {
    fetch("/api/public/state-admins")
      .then((r) => r.json())
      .then((d) => {
        if (d.state_admins?.length) setStateAdmins(d.state_admins);
      })
      .catch(() => {});
  }, []);

  const doLogin = async (em, pw) => {
    setError("");
    if (!em.trim() || !pw) {
      setError("Please enter both your email address and password.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ email: em.trim(), password: pw }),
      });
      let data = {};
      try {
        data = await res.json();
      } catch {
        setError("Server returned an unexpected response. Confirm the Flask backend is running on port 5000.");
        return;
      }
      if (!res.ok) {
        setError(data.error || "Invalid email or password.");
        return;
      }
      setUser(data.user);
      if (data.user.role === "admin") router.push("/governance");
      else if (data.user.role === "officer" || data.user.role === "state_admin") router.push("/dashboard");
      else router.push("/my-grievances");
    } catch {
      setError("Could not connect to Flask backend on port 5000.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-wrap">
      <div className="card">
        <div className="auth-card-head">
          <div className="auth-icon-badge"><LogIn size={20} /></div>
          <div>
            <h1 style={{ fontSize: "1.45rem", marginBottom: ".2rem" }}>Sign In to Portal</h1>
            <p className="muted small">Role-based access for Citizens, District Officers, State/UT Nodal Officers &amp; National Admin.</p>
          </div>
        </div>

        {error && (
          <div className="auth-alert auth-alert-danger" role="alert">
            <AlertTriangle size={18} style={{ flexShrink: 0 }} />
            <div><strong>Sign In Warning:</strong> {error}</div>
          </div>
        )}

        <form onSubmit={(e) => { e.preventDefault(); doLogin(email, password); }} noValidate>
          <div className="form-group">
            <label htmlFor="login_email">Email Address</label>
            <input
              id="login_email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              required
            />
          </div>
          <div className="form-group">
            <label htmlFor="login_pw">Password</label>
            <div className="password-wrap">
              <input
                id="login_pw"
                type={showPw ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password"
                required
              />
              <button
                type="button"
                className="pw-toggle-btn"
                onClick={() => setShowPw((s) => !s)}
                aria-label="Toggle password visibility"
              >
                {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>
          <button type="submit" disabled={submitting} className="btn btn-primary btn-full">
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>
        <p className="muted small" style={{ marginTop: "1rem", textAlign: "center" }}>
          New citizen? <Link href="/register"><strong>Create a Citizen Account &rarr;</strong></Link>
        </p>
      </div>

      <div className="card">
        <h3 style={{ display: "flex", alignItems: "center", gap: ".45rem" }}>
          <KeyRound size={18} style={{ color: "var(--primary)" }} /> Instant Demo Role Accounts
        </h3>
        <p className="muted small">Click any role below to sign in immediately and test strict 4-tier RBAC.</p>
        <div className="demo-grid">
          <button type="button" className="demo-btn" disabled={submitting} onClick={() => doLogin("sunita@citizen.in", "citizen123")}>
            <div className="demo-head"><span>Citizen — Sunita Devi</span><span className="role-tag">Citizen</span></div>
            <div className="demo-sub">Lodge complaints with Voice AI, view My Grievances &amp; confirm/reopen closures.</div>
          </button>
          <button type="button" className="demo-btn" disabled={submitting} onClick={() => doLogin("rajesh.drainage@gov.in", "officer123")}>
            <div className="demo-head"><span>Officer — Er. Rajesh Sharma</span><span className="role-tag role-tag-officer">Amritsar • Drainage</span></div>
            <div className="demo-sub">Scoped strictly to Municipal Engineering &amp; Drainage in Amritsar, Punjab.</div>
          </button>
          <button type="button" className="demo-btn" disabled={submitting} onClick={() => doLogin("amanpreet.law@gov.in", "officer123")}>
            <div className="demo-head"><span>Officer — Sh. Amanpreet Gill (IPS)</span><span className="role-tag role-tag-officer">Ludhiana • Law &amp; Order</span></div>
            <div className="demo-sub">Scoped strictly to Law &amp; Order tickets in Ludhiana, Punjab.</div>
          </button>
          <div className="demo-btn" style={{ cursor: "default" }}>
            <div className="demo-head" style={{ marginBottom: 8 }}>
              <span>State / UT Nodal Admin (All 28 States &amp; 8 UTs)</span>
              <span className="role-tag role-tag-officer">36 Admins</span>
            </div>
            <div className="state-picker-row">
              <select
                value={selectedStateEmail}
                onChange={(e) => setSelectedStateEmail(e.target.value)}
                aria-label="Select State or Union Territory Admin"
              >
                <optgroup label="28 States">
                  {stateAdmins.filter((a) => a.region_type === "State").map((a) => (
                    <option key={a.email} value={a.email}>{a.state_ut} ({a.email})</option>
                  ))}
                </optgroup>
                <optgroup label="8 Union Territories">
                  {stateAdmins.filter((a) => a.region_type === "Union Territory").map((a) => (
                    <option key={a.email} value={a.email}>{a.state_ut} — UT ({a.email})</option>
                  ))}
                </optgroup>
              </select>
              <button type="button" disabled={submitting} className="btn btn-sm btn-primary" onClick={() => doLogin(selectedStateEmail, "state123")}>
                Sign In
              </button>
            </div>
          </div>
          <button type="button" className="demo-btn" disabled={submitting} onClick={() => doLogin("admin@gov.in", "admin123")}>
            <div className="demo-head"><span>National Chief Admin — Commissioner V. Gill</span><span className="role-tag role-tag-admin">National Admin</span></div>
            <div className="demo-sub">Full access across all 36 regions, 8 departments, AI Copilot &amp; 4,144+ officers.</div>
          </button>
        </div>
      </div>
    </div>
  );
}
