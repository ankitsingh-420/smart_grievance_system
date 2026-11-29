"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Home, FilePlus2, FolderHeart, SearchCheck, Award, ShieldCheck, Sparkles, BarChart3, Moon, Sun, Info, PhoneCall } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import NotificationBell from "@/components/NotificationBell";

export default function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const { user, llmStatus, logout, theme, toggleTheme } = useAuth();

  const handleLogout = async () => {
    await logout();
    router.push("/");
  };

  const isActive = (path) => (pathname === path ? "active" : "");

  return (
    <>
      <div className="tricolor-bar" aria-hidden="true" />
      <div className="gov-strip">
        <div className="container gov-strip-inner">
          <span><strong>भारत सरकार • DIGITAL CIVIC REDRESSAL</strong> &nbsp;|&nbsp; सत्यमेव जयते (Satyameva Jayate)</span>
          <span className="gov-strip-right">
            {llmStatus?.enabled ? (
              <><span className="live-dot" /> Live AI: {llmStatus.provider?.toUpperCase()}</>
            ) : (
              <><span className="live-dot live-dot-ml" /> Scikit-learn ML Active</>
            )}
          </span>
        </div>
      </div>

      <header className="navbar">
        <div className="container nav-inner">
          <Link href="/" className="brand">
            <img src="/img/satyamev-jayate.svg" alt="Satyameva Jayate Emblem" className="emblem-logo" />
            <div>
              <div className="brand-title">SmartGrievance AI</div>
              <div className="brand-sub">सत्यमेव जयते &bull; National Civic Redressal Portal</div>
            </div>
          </Link>

          <div className="nav-right">
            <nav className="nav-links">
              <Link href="/" className={isActive("/")}><Home size={15} /> Home</Link>
              {user && (user.role === "citizen" || user.role === "admin") && (
                <>
                  <Link href="/submit" className={isActive("/submit")}><FilePlus2 size={15} /> Submit</Link>
                  <Link href="/my-grievances" className={isActive("/my-grievances")}><FolderHeart size={15} /> My Grievances</Link>
                </>
              )}
              <Link href="/track" className={isActive("/track")}><SearchCheck size={15} /> Track</Link>
              <Link href="/governance" className={isActive("/governance")}><Award size={15} /> Governance</Link>
              <Link href="/about" className={isActive("/about")}><Info size={15} /> About</Link>
              <Link href="/contact" className={isActive("/contact")}><PhoneCall size={15} /> Contact</Link>
              {user && (user.role === "officer" || user.role === "state_admin" || user.role === "admin") && (
                <>
                  <Link href="/dashboard" className={isActive("/dashboard")}><ShieldCheck size={15} /> {user.role === "admin" ? "All Tickets" : "Officer Queue"}</Link>
                  <Link href="/intelligence" className={isActive("/intelligence")}><Sparkles size={15} /> AI Copilot</Link>
                  <Link href="/analytics" className={isActive("/analytics")}><BarChart3 size={15} /> Analytics</Link>
                </>
              )}
            </nav>

            <NotificationBell />

            {user ? (
              <div className="user-pill">
                <span>{user.full_name.split(" ")[0]}</span>
                <span className={`role-tag role-tag-${user.role}`}>{user.role}</span>
                <button onClick={handleLogout} style={{ background: "none", border: "none", color: "#fca5a5", cursor: "pointer", fontWeight: 700, marginLeft: 4 }}>Logout</button>
              </div>
            ) : (
              <>
                <Link href="/login" className="btn btn-sm btn-outline">Sign In</Link>
                <Link href="/register" className="btn btn-sm btn-primary">Sign Up</Link>
              </>
            )}

            <button onClick={toggleTheme} className="theme-toggle" title="Toggle Dark / Light Mode" aria-label="Toggle theme">
              {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
            </button>
          </div>
        </div>
      </header>
    </>
  );
}
