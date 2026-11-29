import re
from .llm_client import call_llm, get_llm_status


def get_chatbot_response(message: str, lookup_ticket_fn) -> dict:
    msg = (message or "").strip()
    lower = msg.lower()

    # Check if user referenced a Ticket ID
    ticket = None
    tid = None
    m = re.search(r"GRV-\d{4}-\d{4}", msg, re.I)
    if m:
        tid = m.group(0).upper()
        ticket = lookup_ticket_fn(tid)

    # Try Live LLM API first (grounded on real ticket data if present)
    llm_status = get_llm_status()
    if llm_status["enabled"]:
        sys_prompt = (
            "You are the SmartGrievance AI Citizen Assistant for a municipal e-Governance portal. "
            "Be concise, helpful, and factual (max 4 sentences). You can reply in English or Hinglish matching the user. "
            "SLA rules: Critical=12h, High=48h, Medium=72h, Low=120h. "
            "Departments: Municipal Engineering & Drainage, Roads & Public Works (PWD), Electricity & Street Lighting, "
            "Water Supply & Sanitation, Public Health & Safety, Social Welfare & Pensions, General Administration."
        )
        context = ""
        if ticket:
            context = (
                f"\n[LIVE DATABASE RECORD FOR {tid}]: "
                f"Title='{ticket['title']}', Status='{ticket['status']}', Dept='{ticket['department']}', "
                f"Officer='{ticket['assigned_officer']}', Priority='{ticket['priority']}', "
                f"SLA={ticket['sla_hours']}h, Escalated={bool(ticket.get('is_escalated'))}, "
                f"Notes='{ticket.get('resolution_notes') or 'None'}'."
            )
        elif tid:
            context = f"\n[LIVE DATABASE LOOKUP]: Ticket {tid} was NOT found in the database."

        llm_reply = call_llm(f"Citizen message: {msg}{context}", system_instruction=sys_prompt)
        if llm_reply:
            return {
                "reply": llm_reply,
                "engine": f"{llm_status['provider'].upper()} ({llm_status['model']})",
                "suggestions": ["Track GRV-2026-1001", "SLA timelines", "How does AI fake detection work?"],
            }

    # Deterministic fallback when no LLM API key is configured
    if tid:
        if ticket:
            sla_note = "ESCALATED (SLA Breached)" if ticket.get("is_escalated") else f"SLA Target: {ticket['sla_hours']} hrs"
            return {
                "reply": (
                    f"Ticket {tid} ({ticket['title']}) is currently **{ticket['status']}**.\n"
                    f"• Department: {ticket['department']}\n"
                    f"• Assigned Officer: {ticket['assigned_officer']}\n"
                    f"• Priority: {ticket['priority']} | {sla_note}"
                ),
                "engine": "Local Fallback",
                "suggestions": ["SLA timelines", "Submit a new complaint", "List departments"],
            }
        return {"reply": f"Could not find Tracking ID **{tid}**. Check the format (e.g. GRV-2026-1001).", "engine": "Local Fallback", "suggestions": ["Track GRV-2026-1001"]}

    if any(w in lower for w in ["hello", "hi", "hey", "namaste"]):
        return {
            "reply": "Hello! I am the Smart Grievance AI Assistant. Share a Tracking ID (e.g. `GRV-2026-1001`) to check live status, or ask about SLAs, departments, or AI fake detection.",
            "engine": "Local Fallback",
            "suggestions": ["Track GRV-2026-1001", "How to submit?", "SLA timelines"],
        }
    if any(w in lower for w in ["submit", "file", "register", "new complaint", "lodge"]):
        return {
            "reply": "Sign in as a Citizen, click **Submit**, describe your issue, pin your GPS location on the map, and optionally attach photo evidence. Our AI verifies authenticity, checks duplicates, and routes it automatically.",
            "engine": "Local Fallback",
            "suggestions": ["How does AI fake detection work?", "SLA timelines"],
        }
    if any(w in lower for w in ["sla", "time", "long", "days", "hours", "escalat"]):
        return {
            "reply": "Automated SLA windows by AI Priority:\n• **Critical**: 12 hours\n• **High**: 48 hours\n• **Medium**: 72 hours\n• **Low**: 120 hours\nOverdue tickets auto-escalate to the Zonal Department Head.",
            "engine": "Local Fallback",
            "suggestions": ["Track GRV-2026-1001", "List departments"],
        }
    if any(w in lower for w in ["fake", "duplicate", "manipulat", "photo", "image", "ai"]):
        return {
            "reply": "Every complaint undergoes real-time Scikit-learn ML + LLM verification, TF-IDF + GPS duplicate checks, and Image Forensics (EXIF metadata, Error Level Analysis, perceptual dHash, and Vision verification) to quarantine fake submissions.",
            "engine": "Local Fallback",
            "suggestions": ["How to submit?", "SLA timelines"],
        }
    return {
        "reply": "Type a Tracking ID like `GRV-2026-1001` for live status, or ask about filing complaints, SLA timelines, or AI fake detection. (Add GEMINI_API_KEY or GROQ_API_KEY in .env for full conversational LLM replies.)",
        "engine": "Local Fallback",
        "suggestions": ["Track GRV-2026-1001", "How to submit?", "SLA timelines"],
    }
