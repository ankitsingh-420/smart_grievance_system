"""
Predictive Analytics, Complaint Forecasting, Proactive SLA Risk Prediction,
and Generative AI Governance Copilot.
"""
from datetime import datetime
import numpy as np
from sklearn.linear_model import LinearRegression
from .llm_client import call_llm, get_llm_status


FORECAST_CATEGORIES = [
    ("Waste Management", [18, 21, 24, 23, 27, 30]),
    ("Mosquito / Vector Control", [10, 12, 16, 20, 25, 29]),
    ("Water Supply Issues", [14, 15, 19, 18, 22, 24]),
    ("Streetlight Failures", [11, 13, 12, 15, 16, 18]),
    ("Road Maintenance", [16, 18, 20, 22, 21, 25]),
    ("Public Health", [8, 9, 11, 13, 14, 17]),
]


def generate_complaint_forecast(complaints: list) -> dict:
    """Use Scikit-learn LinearRegression to forecast next 4 weeks of civic complaint volume."""
    dept_boost = {}
    for c in complaints:
        d = c.get("department", "")
        dept_boost[d] = dept_boost.get(d, 0) + 1

    weeks_hist = np.array([[1], [2], [3], [4], [5], [6]])
    weeks_future = np.array([[7], [8], [9], [10]])

    category_forecasts = []
    total_next_4w = [0, 0, 0, 0]

    for name, hist in FORECAST_CATEGORIES:
        # Calibrate slightly using live DB volume
        live_bump = 0
        if "Waste" in name or "Water" in name:
            live_bump = dept_boost.get("Water Supply & Sanitation", 0)
        elif "Mosquito" in name or "Health" in name:
            live_bump = dept_boost.get("Public Health & Safety", 0)
        elif "Streetlight" in name:
            live_bump = dept_boost.get("Electricity & Street Lighting", 0)
        elif "Road" in name:
            live_bump = dept_boost.get("Roads & Public Works (PWD)", 0)

        y = np.array([v + live_bump for v in hist], dtype=float)
        model = LinearRegression().fit(weeks_hist, y)
        preds = [max(2, int(round(p))) for p in model.predict(weeks_future)]
        for i in range(4):
            total_next_4w[i] += preds[i]

        trend_pct = round(((preds[-1] - y[-1]) / max(1, y[-1])) * 100, 1)
        category_forecasts.append({
            "category": name,
            "current_week": int(y[-1]),
            "next_week": preds[0],
            "week_4_projected": preds[-1],
            "trend_pct": trend_pct,
            "weekly_series": preds,
        })

    category_forecasts.sort(key=lambda x: x["trend_pct"], reverse=True)
    return {
        "labels": ["Week +1", "Week +2", "Week +3", "Week +4"],
        "total_projected": total_next_4w,
        "categories": category_forecasts,
        "highest_growth_area": category_forecasts[0]["category"],
    }


def predict_sla_risks(complaints: list) -> list:
    """Proactively identify open tickets at risk of breaching SLA BEFORE the deadline passes."""
    now = datetime.now()
    at_risk = []

    for c in complaints:
        if c.get("status") in ("Resolved", "Closed", "Rejected (Fake)", "Merged Duplicate"):
            continue
        try:
            created_dt = datetime.strptime(c["created_at"][:19], "%Y-%m-%d %H:%M:%S")
            sla_h = max(1, int(c.get("sla_hours") or 48))
            elapsed_h = max(0.0, (now - created_dt).total_seconds() / 3600.0)
            elapsed_pct = round((elapsed_h / sla_h) * 100, 1)
        except Exception:
            elapsed_pct = 50.0
            sla_h = 48
            elapsed_h = 24.0

        # Risk score combines elapsed time % + priority urgency
        prio_bonus = 25 if c.get("priority") == "Critical" else (12 if c.get("priority") == "High" else 0)
        risk_score = min(100, int(round(elapsed_pct * 0.8 + prio_bonus)))

        if c.get("is_escalated") or elapsed_pct >= 55 or risk_score >= 65:
            remaining_h = round(sla_h - elapsed_h, 1)
            at_risk.append({
                "ticket_id": c["ticket_id"],
                "title": c["title"],
                "department": c["department"],
                "assigned_officer": c["assigned_officer"],
                "priority": c["priority"],
                "status": c["status"],
                "elapsed_pct": min(150.0, elapsed_pct),
                "remaining_hours": remaining_h,
                "risk_score": risk_score,
                "recommendation": (
                    "IMMEDIATE ESCALATION: SLA already breached — reassign field crew now."
                    if remaining_h <= 0
                    else f"PROACTIVE ALERT: Only {remaining_h}h left — dispatch supervisor to prevent SLA breach."
                ),
            })

    at_risk.sort(key=lambda x: x["risk_score"], reverse=True)
    return at_risk


def answer_copilot_query(question: str, complaints: list, gov: dict, forecast: dict, sla_risks: list) -> dict:
    """Generative AI Governance Copilot answering executive natural-language queries from live DB state."""
    q = (question or "").strip()
    lower = q.lower()

    # Build structured live telemetry snapshot
    pending_by_dept = {}
    ward_counts = {}
    for c in complaints:
        if c["status"] not in ("Resolved", "Closed", "Rejected (Fake)", "Merged Duplicate"):
            pending_by_dept[c["department"]] = pending_by_dept.get(c["department"], 0) + 1
        ents = c.get("extracted_entities") or {}
        ward = ents.get("ward") if isinstance(ents, dict) else "Central Zone"
        ward_counts[ward] = ward_counts.get(ward, 0) + 1

    top_pending = sorted(pending_by_dept.items(), key=lambda x: x[1], reverse=True)
    top_wards = sorted(ward_counts.items(), key=lambda x: x[1], reverse=True)
    lowest_sat = sorted(gov["leaderboard"], key=lambda x: x["avg_rating"])

    # Try Live LLM first
    llm_status = get_llm_status()
    if llm_status["enabled"]:
        sys_prompt = (
            "You are the Generative AI Governance Copilot for a Municipal Commissioner. "
            "Answer the administrator's question concisely (3-5 bullet points or 1 crisp paragraph) "
            "strictly using the LIVE DATABASE SNAPSHOT provided. Cite exact numbers and ticket IDs."
        )
        snapshot = (
            f"City Governance Index: {gov['city_governance_index']}/100\n"
            f"Pending by Dept: {top_pending}\n"
            f"Top Hotspot Wards: {top_wards[:5]}\n"
            f"At-Risk SLA Tickets: {[(r['ticket_id'], r['department'], r['remaining_hours']) for r in sla_risks[:5]]}\n"
            f"Lowest Citizen Satisfaction Depts: {[(d['department'], d['avg_rating'], d['grade']) for d in lowest_sat[:3]]}\n"
            f"30-Day Forecast Highest Growth Category: {forecast['highest_growth_area']} (Weekly totals: {forecast['total_projected']})"
        )
        reply = call_llm(f"Executive Question: {q}\n\nLIVE SNAPSHOT:\n{snapshot}", system_instruction=sys_prompt)
        if reply:
            return {"answer": reply, "engine": f"LIVE LLM ({llm_status['provider'].upper()}: {llm_status['model']})"}

    # Intelligent SQL-grounded deterministic fallback when offline
    if any(w in lower for w in ["pending", "backlog", "highest"]):
        lines = [f"• **{d}**: {cnt} pending ticket(s)" for d, cnt in top_pending[:4]] or ["• No pending complaints currently!"]
        ans = "**Departments with Highest Pending Complaints:**\n" + "\n".join(lines)
    elif any(w in lower for w in ["sla", "breach", "delay", "overdue", "risk"]):
        if sla_risks:
            lines = [f"• **{r['ticket_id']}** ({r['department']}) — {r['recommendation']}" for r in sla_risks[:4]]
            ans = "**Proactive SLA Breach Risk Watchlist:**\n" + "\n".join(lines)
        else:
            ans = "All active grievances are currently well within their SLA timelines."
    elif any(w in lower for w in ["forecast", "next month", "predict", "future", "likely to generate"]):
        top_cats = forecast["categories"][:3]
        lines = [f"• **{c['category']}**: projected {c['week_4_projected']} tickets/wk ({'+' if c['trend_pct']>=0 else ''}{c['trend_pct']}% trend)" for c in top_cats]
        hot_ward = top_wards[0][0] if top_wards else "Ward 12"
        ans = f"**30-Day Predictive Complaint Forecast (Hotspot: {hot_ward}):**\n" + "\n".join(lines)
    elif any(w in lower for w in ["satisfaction", "rating", "lowest", "worst", "underperform"]):
        lines = [f"• **{d['department']}**: ★ {d['avg_rating']}/5 | Governance Score: {d['governance_score']}/100 (Grade {d['grade']})" for d in lowest_sat[:3]]
        ans = "**Departments with Lowest Citizen Satisfaction / Governance Scores:**\n" + "\n".join(lines)
    elif any(w in lower for w in ["recurring", "hotspot", "area", "ward", "root cause"]):
        lines = [f"• **{w}**: {cnt} reported civic incident(s)" for w, cnt in top_wards[:4]]
        ans = "**Top Recurring Civic Hotspots & Root-Cause Areas:**\n" + "\n".join(lines) + "\n*Recommendation: Schedule preventive municipal engineering audit in the top ward.*"
    else:
        ans = (
            f"**Executive Governance Snapshot (City Index: {gov['city_governance_index']}/100):**\n"
            f"• Top Department: **{gov['top_department']['department']}** (Grade {gov['top_department']['grade']})\n"
            f"• Needs Attention: **{gov['bottom_department']['department']}** ({gov['bottom_department']['escalated']} escalated)\n"
            f"• Proactive SLA Alerts: **{len(sla_risks)}** ticket(s) require supervisory intervention\n"
            f"• Fastest Growing Forecast Category: **{forecast['highest_growth_area']}**"
        )

    return {"answer": ans, "engine": "SQL-Grounded Copilot Engine (Add API key in .env for Generative LLM)"}
