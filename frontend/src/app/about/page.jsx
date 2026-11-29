"use client";
import Link from "next/link";
import { ShieldCheck, Cpu, Users, Scale, AlertTriangle, CheckCircle2, Camera, MapPin, ArrowRight } from "lucide-react";

const SCENARIOS = [
  {
    tag: "Scenario 1 • Duplicate Flood & School Safety",
    title: "Blocked Drainage Outside a Primary School",
    problem: "After monsoon rains, a choked drain outside Ward 12 Primary School floods the road. 40 parents file separate complaints on WhatsApp, Portal, and Call Center—clogging the municipal queue while children wade through sewage.",
    solution: "Our AI detects the school-safety keywords and immediately marks it Critical (12h SLA), groups all 40 reports under one Master Ticket using TF-IDF + GPS proximity, and routes it directly to that exact District's Drainage Engineer.",
  },
  {
    tag: "Scenario 2 • Fake Complaints & Recycled Photos",
    title: "Bot Spam & Politically Motivated Fake Reports",
    problem: "Spammers flood civic portals with gibberish text or upload old, downloaded photos from another city to waste field crews' time and distort department ratings.",
    solution: "Before a ticket reaches an officer, our 4-layer Forensics Engine runs character-level ML spam detection, EXIF metadata inspection, JPEG Error Level Analysis (ELA), and 64-bit perceptual dHash to quarantine fake or recycled photos automatically.",
  },
  {
    tag: "Scenario 3 • False Closures & Accountability",
    title: "Officer Marks a Pothole 'Resolved' Without Repairing It",
    problem: "In traditional portals, field staff sometimes close tickets on paper—or re-upload the original photo—leaving citizens helpless with no audit trail.",
    solution: "Officers must upload an After-Work photo audited by our AI QA Verifier (comparing Before vs. After dHash + Vision checks). Even after resolution, only the citizen can Confirm & Close—or Reopen the ticket, which directly impacts that department's public Governance Grade.",
  },
  {
    tag: "Scenario 4 • Federal Scale & Equal Rights",
    title: "Equal Voice Across All 28 States & 8 Union Territories",
    problem: "Citizens in Union Territories like Ladakh, Lakshadweep, or Andaman & Nicobar—or smaller districts—often lack structured escalation paths when local offices ignore issues.",
    solution: "Our 4-tier National Federal Hierarchy maps all 28 States, 8 UTs, 518+ districts, and 8 departments to dedicated District Officers, 36 State/UT Nodal Admins, and a National Chief Admin with automatic SLA breach escalation and a direct Vigilance Desk.",
  },
];

export default function AboutPage() {
  return (
    <>
      <section className="hero" style={{ marginBottom: "1.5rem" }}>
        <div className="hero-content">
          <span className="pill"><Scale size={14} /> About SmartGrievance AI &bull; सत्यमेव जयते</span>
          <h1>Why This Platform Exists: Transparent, Predictive &amp; Accountable Civic Governance</h1>
          <p>
            Public grievance portals shouldn&apos;t be black holes where complaints disappear. SmartGrievance AI was built to bridge the trust gap between Indian citizens and government departments—combining Artificial Intelligence, forensic verification, and strict district-level accountability across all 28 States and 8 Union Territories.
          </p>
          <div className="hero-actions">
            <Link href="/submit" className="btn btn-primary">Lodge a Grievance <ArrowRight size={15} /></Link>
            <Link href="/contact" className="btn btn-outline">Report a System Flaw or Corruption</Link>
          </div>
        </div>
      </section>

      {/* Core Mission Pillars */}
      <section className="kpi-grid" style={{ marginBottom: "1.5rem" }}>
        <div className="kpi-card">
          <div className="kpi-top"><span className="kpi-label">What We Automate</span><span className="kpi-icon"><Cpu size={18} /></span></div>
          <div style={{ fontWeight: 800, fontSize: "1.05rem", marginTop: 6 }}>Instant AI Routing &amp; SLA</div>
          <p className="small muted" style={{ marginTop: 4 }}>Classifies complaints into 8 departments (including Law &amp; Order) and assigns the exact District Officer in under 1 second.</p>
        </div>
        <div className="kpi-card kpi-success">
          <div className="kpi-top"><span className="kpi-label">How We Protect Truth</span><span className="kpi-icon"><ShieldCheck size={18} /></span></div>
          <div style={{ fontWeight: 800, fontSize: "1.05rem", marginTop: 6 }}>Anti-Fake &amp; Photo Forensics</div>
          <p className="small muted" style={{ marginTop: 4 }}>Filters bot spam, Photoshopped evidence, and recycled photos so real citizen emergencies get priority.</p>
        </div>
        <div className="kpi-card kpi-info">
          <div className="kpi-top"><span className="kpi-label">How We Verify Work</span><span className="kpi-icon"><Camera size={18} /></span></div>
          <div style={{ fontWeight: 800, fontSize: "1.05rem", marginTop: 6 }}>Before/After QA Audits</div>
          <p className="small muted" style={{ marginTop: 4 }}>Validates officer completion photos and lets citizens confirm or reopen closures—preventing fake paper resolutions.</p>
        </div>
        <div className="kpi-card kpi-warn">
          <div className="kpi-top"><span className="kpi-label">National Coverage</span><span className="kpi-icon"><MapPin size={18} /></span></div>
          <div style={{ fontWeight: 800, fontSize: "1.05rem", marginTop: 6 }}>28 States + 8 UTs</div>
          <p className="small muted" style={{ marginTop: 4 }}>4-tier federal hierarchy with 4,144+ district officers, 36 State/UT Nodal Admins, and 1 National Chief Admin.</p>
        </div>
      </section>

      {/* Real-Life Civic Scenarios */}
      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <h2 style={{ marginBottom: ".35rem" }}>Real-Life Scenarios: How SmartGrievance AI Solves Everyday Civic Problems</h2>
        <p className="muted small" style={{ marginBottom: "1.25rem" }}>Concrete examples of why traditional complaint portals fail and how our architecture resolves each bottleneck.</p>
        <div className="two-col-grid">
          {SCENARIOS.map((sc) => (
            <div key={sc.title} className="info-box" style={{ display: "flex", flexDirection: "column", gap: ".55rem" }}>
              <span className="badge badge-medium" style={{ alignSelf: "flex-start" }}>{sc.tag}</span>
              <h3 style={{ fontSize: "1.05rem" }}>{sc.title}</h3>
              <div className="small">
                <strong className="text-danger" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                  <AlertTriangle size={14} /> The Real-World Problem:
                </strong>{" "}
                <span className="muted">{sc.problem}</span>
              </div>
              <div className="small">
                <strong className="text-success" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                  <CheckCircle2 size={14} /> How Our Platform Solves It:
                </strong>{" "}
                <span>{sc.solution}</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* 4-Tier Power & Accountability Hierarchy */}
      <div className="card">
        <h2 style={{ display: "flex", alignItems: "center", gap: ".5rem", marginBottom: ".75rem" }}>
          <Users size={20} style={{ color: "var(--primary)" }} /> 4-Tier Power &amp; Accountability Hierarchy
        </h2>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr><th>Tier</th><th>Role</th><th>Jurisdiction</th><th>Core Responsibility</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Tier 1</strong></td>
                <td><span className="role-tag role-tag-admin">National Chief Admin</span></td>
                <td>All 28 States &amp; 8 UTs</td>
                <td>National oversight, dynamic department creation, officer transfers, AI Copilot, and National Vigilance resolution.</td>
              </tr>
              <tr>
                <td><strong>Tier 2</strong></td>
                <td><span className="role-tag role-tag-officer">State / UT Nodal Admin (36)</span></td>
                <td>All Districts in 1 State or UT</td>
                <td>Monitors all districts and departments within their State/UT, handles SLA escalations and State Vigilance reports.</td>
              </tr>
              <tr>
                <td><strong>Tier 3</strong></td>
                <td><span className="role-tag role-tag-officer">District Dept Officer (4,144+)</span></td>
                <td>1 Department × 1 District</td>
                <td>Executes field inspections, uploads After-Work QA verification photos, and resolves local district grievances.</td>
              </tr>
              <tr>
                <td><strong>Tier 4</strong></td>
                <td><span className="role-tag">Citizen</span></td>
                <td>Any State or Union Territory</td>
                <td>Files multi-channel/Voice AI grievances, tracks 6-step progress, confirms/reopens closures, and reports corruption.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
