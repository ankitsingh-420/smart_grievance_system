"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertTriangle, CheckCircle2, Eye, EyeOff, UserPlus } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export default function RegisterPage() {
  const router = useRouter();
  const { setUser } = useAuth();
  const [hierarchy, setHierarchy] = useState(null);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    state_ut: "Punjab",
    district: "Ludhiana",
    password: "",
    confirm: "",
  });
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState("");
  const [errorField, setErrorField] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    fetch("/api/india-hierarchy")
      .then((r) => r.json())
      .then(setHierarchy)
      .catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setErrorField("");
    setSuccess("");

    if (form.full_name.trim().length < 2) {
      setError("Please enter your full name (at least 2 characters).");
      setErrorField("full_name");
      return;
    }
    const phoneDigits = form.phone.replace(/\D/g, "");
    if (form.phone.trim() && phoneDigits.length < 10) {
      setError("Please enter a valid 10-digit mobile number.");
      setErrorField("phone");
      return;
    }
    if (form.password.length < 6) {
      setError("Password must be at least 6 characters long.");
      setErrorField("password");
      return;
    }
    if (form.password !== form.confirm) {
      setError("Passwords do not match. Please re-enter both password fields.");
      setErrorField("confirm");
      return;
    }

    setSubmitting(true);
    try {
      const res = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(form),
      });
      let data = {};
      try {
        data = await res.json();
      } catch {
        setError("Server returned an unexpected response. Make sure the Flask backend is running on port 5000.");
        return;
      }
      if (!res.ok) {
        setError(data.error || "Registration failed. Please check your details and try again.");
        if (data.field) setErrorField(data.field);
        return;
      }
      setSuccess("Account created successfully! Redirecting to your Citizen Portal...");
      setUser(data.user);
      setTimeout(() => router.push("/my-grievances"), 500);
    } catch {
      setError("Unable to reach the server. Please confirm the Flask backend is running on port 5000.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page-shell">
      <div className="card auth-single">
        <div className="auth-card-head">
          <div className="auth-icon-badge"><UserPlus size={20} /></div>
          <div>
            <h1 style={{ fontSize: "1.45rem", marginBottom: ".2rem" }}>Create Citizen Account</h1>
            <p className="muted small">Register to lodge grievances, track live resolutions, and rate civic services.</p>
          </div>
        </div>

        {error && (
          <div className="auth-alert auth-alert-danger" role="alert">
            <AlertTriangle size={18} style={{ flexShrink: 0 }} />
            <div>
              <strong>Registration Warning:</strong> {error}
            </div>
          </div>
        )}

        {success && (
          <div className="auth-alert auth-alert-success" role="status">
            <CheckCircle2 size={18} style={{ flexShrink: 0 }} />
            <div>{success}</div>
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate>
          <div className="form-group">
            <label htmlFor="reg_name">Full Name *</label>
            <input
              id="reg_name"
              type="text"
              className={errorField === "full_name" ? "input-error" : ""}
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              placeholder="e.g. Ankit Singh"
              required
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="reg_email">Email Address *</label>
              <input
                id="reg_email"
                type="email"
                className={errorField === "email" ? "input-error" : ""}
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                placeholder="you@example.com"
                required
              />
            </div>
            <div className="form-group">
              <label htmlFor="reg_phone">Phone Number</label>
              <input
                id="reg_phone"
                type="text"
                className={errorField === "phone" ? "input-error" : ""}
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                placeholder="+91-98XXXXXXXX"
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="reg_state">State / Union Territory *</label>
              <select
                id="reg_state"
                value={form.state_ut}
                onChange={(e) => {
                  const st = e.target.value;
                  const firstDist = hierarchy?.regions?.[st]?.districts?.[0] || "";
                  setForm({ ...form, state_ut: st, district: firstDist });
                }}
              >
                <optgroup label="28 States">
                  {(hierarchy?.states || ["Punjab"]).map((st) => (
                    <option key={st} value={st}>{st}</option>
                  ))}
                </optgroup>
                <optgroup label="8 Union Territories">
                  {(hierarchy?.union_territories || ["Delhi (NCT)"]).map((ut) => (
                    <option key={ut} value={ut}>{ut} (UT)</option>
                  ))}
                </optgroup>
              </select>
            </div>
            <div className="form-group">
              <label htmlFor="reg_dist">District *</label>
              <select
                id="reg_dist"
                value={form.district}
                onChange={(e) => setForm({ ...form, district: e.target.value })}
              >
                {(hierarchy?.regions?.[form.state_ut]?.districts || ["Ludhiana", "Amritsar"]).map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="reg_pw">Password (min 6) *</label>
              <div className="password-wrap">
                <input
                  id="reg_pw"
                  type={showPw ? "text" : "password"}
                  minLength={6}
                  className={errorField === "password" ? "input-error" : ""}
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  placeholder="Min 6 characters"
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
            <div className="form-group">
              <label htmlFor="reg_confirm">Confirm Password *</label>
              <input
                id="reg_confirm"
                type={showPw ? "text" : "password"}
                minLength={6}
                className={errorField === "confirm" ? "input-error" : ""}
                value={form.confirm}
                onChange={(e) => setForm({ ...form, confirm: e.target.value })}
                placeholder="Re-enter password"
                required
              />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="btn btn-primary btn-full">
            {submitting ? "Creating Account..." : "Create Account & Continue"}
          </button>
        </form>

        <p className="muted small" style={{ marginTop: "1rem", textAlign: "center" }}>
          Already registered? <Link href="/login"><strong>Sign In here</strong></Link>
        </p>
      </div>
    </div>
  );
}
