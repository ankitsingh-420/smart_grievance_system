"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Plus } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export default function MyGrievancesPage() {
  const { user, loading } = useAuth();
  const [items, setItems] = useState([]);

  useEffect(() => {
    if (user) {
      fetch("/api/my-grievances", { credentials: "include" })
        .then((r) => r.json())
        .then((d) => setItems(d.complaints || []));
    }
  }, [user]);

  if (!loading && !user) return <div className="card" style={{ textAlign: "center" }}><h2>Sign In Required</h2><Link href="/login" className="btn btn-primary" style={{ marginTop: "1rem" }}>Sign In</Link></div>;

  return (
    <>
      <div className="section-head" style={{ marginBottom: "1.25rem", flexWrap: "wrap", gap: ".75rem" }}>
        <div><h1 style={{ fontSize: "1.65rem" }}>Welcome, {user?.full_name}</h1><p className="muted small">Your personal civic grievance history and live status.</p></div>
        <Link href="/submit" className="btn btn-primary"><Plus size={16} /> Lodge New Grievance</Link>
      </div>
      <div className="table-wrap">
        <table className="data-table">
          <thead><tr><th>Ticket ID</th><th>Subject &amp; Location</th><th>Department</th><th>Priority</th><th>Status</th><th>Action</th></tr></thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.ticket_id}>
                <td><Link href={`/track?ticket_id=${item.ticket_id}`} className="ticket-link">{item.ticket_id}</Link><div className="small muted">{item.created_at.slice(0, 16)}</div></td>
                <td><strong>{item.title}</strong><div className="small muted">{item.location_text}</div></td>
                <td>{item.department}</td>
                <td><span className={`badge badge-${item.priority.toLowerCase()}`}>{item.priority}</span></td>
                <td><span className="status-pill">{item.status}</span></td>
                <td><Link href={`/track?ticket_id=${item.ticket_id}`} className="btn btn-sm btn-secondary">View Timeline</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
