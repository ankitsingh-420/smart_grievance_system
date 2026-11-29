"use client";
import Link from "next/link";
import { Mail, PhoneCall, ShieldCheck, ExternalLink } from "lucide-react";

export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="tricolor-bar" aria-hidden="true" />
      <div className="container footer-grid">
        {/* Column 1: Brand & Mission */}
        <div className="footer-col">
          <div className="footer-brand">
            <img src="/img/satyamev-jayate.svg" alt="Satyameva Jayate" className="footer-emblem" />
            <div>
              <div className="footer-brand-title">SmartGrievance AI</div>
              <div className="footer-brand-sub">सत्यमेव जयते &bull; National Civic Redressal Portal</div>
            </div>
          </div>
          <p className="footer-desc">
            An AI-powered, citizen-first grievance redressal &amp; anti-corruption governance platform serving all 28 States and 8 Union Territories of India with transparent SLAs and forensic verification.
          </p>
        </div>

        {/* Column 2: Quick Navigation */}
        <div className="footer-col">
          <h4>Portal Links</h4>
          <ul className="footer-links">
            <li><Link href="/">Home</Link></li>
            <li><Link href="/about">About Us &amp; What We Do</Link></li>
            <li><Link href="/track">Track Grievance Status</Link></li>
            <li><Link href="/governance">Department Governance Scorecard</Link></li>
            <li><Link href="/contact">Contact Us &amp; Vigilance Desk</Link></li>
          </ul>
        </div>

        {/* Column 3: Citizen Support */}
        <div className="footer-col">
          <h4>Customer Support &amp; Vigilance</h4>
          <ul className="footer-contact-list">
            <li><PhoneCall size={14} /> <span>24×7 Toll-Free: <strong>1800-11-7382 (SEVA)</strong></span></li>
            <li><Mail size={14} /> <span>support@smartgrievance.gov.in</span></li>
            <li><ShieldCheck size={14} /> <span>vigilance@smartgrievance.gov.in</span></li>
            <li>
              <Link href="/contact" className="footer-support-link">
                Open Citizen Support &amp; Anti-Corruption Desk <ExternalLink size={13} />
              </Link>
            </li>
          </ul>
        </div>

        {/* Column 4: Official Social Media */}
        <div className="footer-col">
          <h4>Connect With Us</h4>
          <p className="footer-desc" style={{ marginBottom: ".75rem" }}>
            Follow official civic alerts, monsoon advisories, and public governance updates:
          </p>
          <div className="social-row">
            <a href="https://x.com" target="_blank" rel="noreferrer" className="social-btn" aria-label="X (Twitter)" title="Follow on X">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
            </a>
            <a href="https://instagram.com" target="_blank" rel="noreferrer" className="social-btn" aria-label="Instagram" title="Follow on Instagram">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect width="20" height="20" x="2" y="2" rx="5" ry="5"/><path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"/><line x1="17.5" x2="17.51" y1="6.5" y2="6.5"/></svg>
            </a>
            <a href="https://facebook.com" target="_blank" rel="noreferrer" className="social-btn" aria-label="Facebook" title="Follow on Facebook">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg>
            </a>
            <a href="https://youtube.com" target="_blank" rel="noreferrer" className="social-btn" aria-label="YouTube" title="Subscribe on YouTube">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg>
            </a>
          </div>
        </div>
      </div>

      <div className="footer-bottom">
        <div className="container footer-bottom-inner">
          <span>&copy; 2026 SmartGrievance AI &bull; Ministry of Digital Civic Governance &bull; सत्यमेव जयते</span>
          <span>Serving 28 States &amp; 8 Union Territories &bull; Citizen Charter &amp; Anti-Corruption Compliant</span>
        </div>
      </div>
    </footer>
  );
}
