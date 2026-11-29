"use client";
import { useEffect, useState, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";
import { Bell, CheckCheck, AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export default function NotificationBell() {
  const { user } = useAuth();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState([]);
  const [unread, setUnread] = useState(0);
  const [pos, setPos] = useState({ top: 72, left: 16, width: 360 });
  const wrapRef = useRef(null);
  const btnRef = useRef(null);

  const fetchNotifs = useCallback(async () => {
    if (!user) return;
    try {
      const res = await fetch("/api/notifications", { credentials: "include" });
      if (res.ok) {
        const d = await res.json();
        setItems(d.notifications || []);
        setUnread(d.unread_count || 0);
      }
    } catch {}
  }, [user]);

  const computePosition = useCallback(() => {
    if (!btnRef.current || typeof window === "undefined") return;
    const rect = btnRef.current.getBoundingClientRect();
    const vw = window.innerWidth;
    const margin = 12;
    const panelWidth = Math.min(370, vw - margin * 2);
    // Prefer right-aligned to bell, but clamp strictly within [margin, vw - panelWidth - margin]
    let left = rect.right - panelWidth;
    if (left < margin) left = margin;
    if (left + panelWidth > vw - margin) left = vw - panelWidth - margin;
    const top = Math.min(rect.bottom + 10, window.innerHeight - 160);
    setPos({ top, left, width: panelWidth });
  }, []);

  useEffect(() => {
    if (!user) {
      setItems([]);
      setUnread(0);
      return;
    }
    fetchNotifs();
    const timer = setInterval(fetchNotifs, 15000);
    return () => clearInterval(timer);
  }, [user, fetchNotifs]);

  useEffect(() => {
    if (!open) return;
    computePosition();
    window.addEventListener("resize", computePosition);
    window.addEventListener("scroll", computePosition, true);
    return () => {
      window.removeEventListener("resize", computePosition);
      window.removeEventListener("scroll", computePosition, true);
    };
  }, [open, computePosition]);

  useEffect(() => {
    const onDocClick = (e) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  if (!user) return null;

  const markReadAndOpen = async (n) => {
    if (!n.is_read) {
      await fetch(`/api/notifications/${n.id}/read`, { method: "POST", credentials: "include" }).catch(() => {});
      setItems((prev) => prev.map((x) => (x.id === n.id ? { ...x, is_read: 1 } : x)));
      setUnread((u) => Math.max(0, u - 1));
    }
    setOpen(false);
    if (n.ticket_id?.startsWith("VIG-")) {
      router.push("/contact");
    } else if (n.ticket_id) {
      router.push(`/track?ticket_id=${encodeURIComponent(n.ticket_id)}`);
    }
  };

  const markAllRead = async () => {
    await fetch("/api/notifications/read-all", { method: "POST", credentials: "include" }).catch(() => {});
    setItems((prev) => prev.map((x) => ({ ...x, is_read: 1 })));
    setUnread(0);
  };

  const renderIcon = (type) => {
    if (type === "alert" || type === "warning") return <AlertTriangle size={15} style={{ color: type === "alert" ? "#ef4444" : "#f59e0b", flexShrink: 0 }} />;
    if (type === "success") return <CheckCircle2 size={15} style={{ color: "#10b981", flexShrink: 0 }} />;
    return <Info size={15} style={{ color: "#0284c7", flexShrink: 0 }} />;
  };

  return (
    <div className="notif-wrap" ref={wrapRef}>
      <button
        ref={btnRef}
        type="button"
        className="notif-bell-btn"
        onClick={() => {
          const next = !open;
          setOpen(next);
          if (next) {
            computePosition();
            fetchNotifs();
          }
        }}
        title="Query Notifications & Message Box"
        aria-label="Notifications"
      >
        <Bell size={17} />
        {unread > 0 && <span className="notif-badge">{unread > 9 ? "9+" : unread}</span>}
      </button>

      {open && (
        <div
          className="notif-dropdown"
          style={{
            position: "fixed",
            top: `${pos.top}px`,
            left: `${pos.left}px`,
            width: `${pos.width}px`,
            right: "auto",
          }}
        >
          <div className="notif-head">
            <span>Query Notifications</span>
            <div style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              {unread > 0 && (
                <button type="button" className="notif-mark-all" onClick={markAllRead}>
                  <CheckCheck size={13} /> Mark all read
                </button>
              )}
              <button
                type="button"
                className="notif-close-btn"
                onClick={() => setOpen(false)}
                aria-label="Close notifications"
              >
                <X size={15} />
              </button>
            </div>
          </div>

          <div className="notif-list">
            {items.length === 0 ? (
              <div className="notif-empty">No notifications or messages yet.</div>
            ) : (
              items.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  className={`notif-item ${n.is_read ? "" : "unread"}`}
                  onClick={() => markReadAndOpen(n)}
                >
                  <div style={{ marginTop: 2 }}>{renderIcon(n.notif_type)}</div>
                  <div className="notif-body">
                    <div className="notif-title-row">
                      <strong>{n.title}</strong>
                      {!n.is_read && <span className="notif-unread-dot" />}
                    </div>
                    <div className="notif-msg">{n.message}</div>
                    <div className="notif-meta">
                      {n.ticket_id && <span className="mono">{n.ticket_id}</span>}
                      <span>{n.created_at?.slice(0, 16)}</span>
                    </div>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
