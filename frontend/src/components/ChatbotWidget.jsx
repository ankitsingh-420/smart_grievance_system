"use client";
import { useState, useRef, useEffect } from "react";
import { Send, X } from "lucide-react";

function HumanAssistantAvatar({ size = 56, waving = true }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 80 80"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="seva-avatar-svg"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="sevaBg" x1="0" y1="0" x2="80" y2="80" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#1e3a5f" />
          <stop offset="100%" stopColor="#0f766e" />
        </linearGradient>
        <linearGradient id="sevaCoat" x1="20" y1="52" x2="60" y2="80" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#0f2942" />
          <stop offset="100%" stopColor="#1e3a5f" />
        </linearGradient>
      </defs>

      {/* Circular Backdrop */}
      <circle cx="40" cy="40" r="38" fill="url(#sevaBg)" />
      <circle cx="40" cy="40" r="36.5" stroke="rgba(255,255,255,0.22)" strokeWidth="1.5" />

      {/* Shoulders & Formal Helpdesk Blazer */}
      <path d="M16 74 C18 58 27 53 40 53 C53 53 62 58 64 74 Z" fill="url(#sevaCoat)" />
      {/* Crisp White Collar / Shirt */}
      <path d="M33 53 L40 64 L47 53 Z" fill="#f8fafc" />
      {/* Subtle Tricolor Lapel Pin */}
      <rect x="48" y="61" width="6" height="1.6" rx="0.6" fill="#FF9933" />
      <rect x="48" y="62.6" width="6" height="1.6" fill="#FFFFFF" />
      <rect x="48" y="64.2" width="6" height="1.6" rx="0.6" fill="#138808" />

      {/* Neck */}
      <rect x="35.5" y="45" width="9" height="10" rx="4" fill="#E6A97A" />

      {/* Hair Back */}
      <path d="M23 35 C23 20 30 14 40 14 C50 14 57 20 57 35 C57 42 54 47 51 49 L29 49 C26 47 23 42 23 35 Z" fill="#1f2937" />

      {/* Face */}
      <ellipse cx="40" cy="34" rx="13.5" ry="15" fill="#F1BA8A" />

      {/* Hair Front / Bangs */}
      <path d="M26 31 C27 21 33 17 41 17 C49 17 54 22 54 31 C50 25 45 23 39 23 C33 23 29 26 26 31 Z" fill="#1f2937" />

      {/* Warm Eyes */}
      <circle cx="34.8" cy="34" r="1.7" fill="#1e293b" />
      <circle cx="45.2" cy="34" r="1.7" fill="#1e293b" />
      <circle cx="35.3" cy="33.4" r="0.55" fill="#ffffff" />
      <circle cx="45.7" cy="33.4" r="0.55" fill="#ffffff" />

      {/* Friendly Eyebrows */}
      <path d="M32 30.5 Q34.8 29 37.5 30.5" stroke="#1f2937" strokeWidth="1.3" strokeLinecap="round" />
      <path d="M42.5 30.5 Q45.2 29 48 30.5" stroke="#1f2937" strokeWidth="1.3" strokeLinecap="round" />

      {/* Subtle Warm Blush */}
      <ellipse cx="31.5" cy="37.5" rx="2.4" ry="1.3" fill="#f43f5e" opacity="0.22" />
      <ellipse cx="48.5" cy="37.5" rx="2.4" ry="1.3" fill="#f43f5e" opacity="0.22" />

      {/* Warm Welcoming Smile */}
      <path d="M35.5 40.5 Q40 44.8 44.5 40.5" stroke="#9a3412" strokeWidth="1.8" strokeLinecap="round" fill="none" />

      {/* Support Headset Band & Mic */}
      <path d="M25.5 33 C25.5 21 32 15.5 40 15.5 C48 15.5 54.5 21 54.5 33" stroke="#e2e8f0" strokeWidth="2.2" fill="none" />
      <rect x="23" y="31" width="3.8" height="8" rx="1.9" fill="#0d9488" stroke="#e2e8f0" strokeWidth="0.9" />
      <rect x="53.2" y="31" width="3.8" height="8" rx="1.9" fill="#0d9488" stroke="#e2e8f0" strokeWidth="0.9" />
      <path d="M54 38 C53 42.5 48.5 43.5 44.5 43" stroke="#cbd5e1" strokeWidth="1.4" strokeLinecap="round" fill="none" />
      <circle cx="44" cy="43" r="1.4" fill="#0d9488" />

      {/* Animated Waving Hand */}
      {waving && (
        <g className="seva-waving-hand">
          {/* Palm & Fingers */}
          <path
            d="M59 54 C57 50 58 45 60.5 44 C61.8 43.4 62.8 44.8 62.4 47 L63.6 43 C64.2 41.6 66 42.2 65.6 44 L65 47.5 L67.2 44.3 C68 43.2 69.5 44.2 68.7 45.7 L66.8 49.5 L69.2 47.2 C70.2 46.3 71.4 47.5 70.4 48.8 L66.5 54.5 C64.5 57.2 60.5 57 59 54 Z"
            fill="#F1BA8A"
            stroke="#c27d4e"
            strokeWidth="0.8"
          />
          {/* Subtle Wave Motion Lines */}
          <path d="M71.5 41.5 Q73.5 43.5 72.5 46" stroke="#fde68a" strokeWidth="1.4" strokeLinecap="round" />
          <path d="M56.5 42.5 Q55.2 44.5 56 46.8" stroke="#fde68a" strokeWidth="1.3" strokeLinecap="round" />
        </g>
      )}
    </svg>
  );
}

export default function ChatbotWidget() {
  const [open, setOpen] = useState(false);
  const [showPrompt, setShowPrompt] = useState(true);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const [messages, setMessages] = useState([
    {
      role: "bot",
      text: "Namaste! I'm Seva Mitra from the Citizen Helpdesk. Share a Ticket ID (e.g. GRV-2026-1001) or ask me about SLAs, departments, or filing a grievance—how may I help you today?",
    },
  ]);
  const [suggestions, setSuggestions] = useState([
    "Track GRV-2026-1001",
    "SLA timelines",
    "How to file a complaint?",
  ]);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open, typing]);

  const sendMessage = async (text) => {
    const clean = (text || "").trim();
    if (!clean) return;
    setOpen(true);
    setShowPrompt(false);
    setMessages((prev) => [...prev, { role: "user", text: clean }]);
    setInput("");
    setTyping(true);
    try {
      const res = await fetch("/api/chatbot", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: clean }),
      });
      const data = await res.json();
      setMessages((prev) => [...prev, { role: "bot", text: data.reply || "I'm here to help—could you rephrase that?" }]);
      if (data.suggestions?.length) setSuggestions(data.suggestions);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "bot", text: "I couldn't reach the helpdesk server right now. Please make sure the backend is running on port 5000." },
      ]);
    } finally {
      setTyping(false);
    }
  };

  return (
    <>
      {/* Humanized Floating Helpdesk Assistant Launcher */}
      <div className="seva-launcher-wrap">
        {!open && showPrompt && (
          <div className="seva-greeting-bubble" onClick={() => { setOpen(true); setShowPrompt(false); }}>
            <div className="seva-greeting-text">
              <span className="seva-greeting-title">Namaste! May I help you?</span>
              <span className="seva-greeting-sub">Seva Mitra &bull; Citizen Helpdesk</span>
            </div>
            <button
              type="button"
              className="seva-bubble-close"
              aria-label="Dismiss greeting"
              onClick={(e) => {
                e.stopPropagation();
                setShowPrompt(false);
              }}
            >
              <X size={13} />
            </button>
          </div>
        )}

        <button
          type="button"
          className="seva-avatar-btn"
          onClick={() => {
            setOpen((o) => !o);
            setShowPrompt(false);
          }}
          aria-label="Open Citizen Helpdesk Assistant"
          title="Seva Mitra — May I help you?"
        >
          <HumanAssistantAvatar size={62} waving={!open} />
          <span className="seva-online-dot" title="Online" />
        </button>
      </div>

      {/* Chat Window */}
      {open && (
        <div className="chatbot-box seva-chatbox">
          <div className="chat-header seva-chat-header">
            <div className="seva-header-info">
              <div className="seva-header-avatar">
                <HumanAssistantAvatar size={38} waving={false} />
                <span className="seva-header-dot" />
              </div>
              <div>
                <div className="seva-header-name">Seva Mitra</div>
                <div className="seva-header-status">Citizen Helpdesk &bull; Online</div>
              </div>
            </div>
            <button onClick={() => setOpen(false)} className="chat-close" aria-label="Close helpdesk">&times;</button>
          </div>

          <div className="chat-messages">
            {messages.map((m, idx) => (
              <div key={idx} className={`chat-msg ${m.role}`}>{m.text}</div>
            ))}
            {typing && (
              <div className="chat-msg bot seva-typing">
                <span /><span /><span />
              </div>
            )}
            <div ref={endRef} />
          </div>

          <div className="chat-suggestions">
            {suggestions.map((s, i) => (
              <button key={i} className="chip" onClick={() => sendMessage(s)}>{s}</button>
            ))}
          </div>

          <form
            className="chat-input-row"
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage(input);
            }}
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Type your question or Ticket ID..."
            />
            <button type="submit" aria-label="Send message" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
              <Send size={14} /> Send
            </button>
          </form>
        </div>
      )}
    </>
  );
}
