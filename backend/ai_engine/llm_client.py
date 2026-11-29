"""
Unified LLM API Client for Smart Grievance Redressal System (v5).
Supports:
  - Google Gemini API (via official google-genai SDK, including Multimodal Vision)
  - Groq API (OpenAI-compatible fast inference)
  - OpenAI API
Automatically falls back to Local Scikit-learn ML Engine if no API key is configured.
"""
import base64
import json
import os
import re
import requests
from config import DEPARTMENTS

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass


def get_llm_status() -> dict:
    """Detect active LLM provider from environment variables."""
    forced = (os.environ.get("LLM_PROVIDER") or "auto").strip().lower()
    gemini_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    groq_key = (os.environ.get("GROQ_API_KEY") or "").strip()
    openai_key = (os.environ.get("OPENAI_API_KEY") or "").strip()

    if forced == "local":
        return {"enabled": False, "provider": "local", "model": "Scikit-learn TF-IDF + LogisticRegression"}

    if (forced in ("auto", "gemini")) and gemini_key:
        return {
            "enabled": True,
            "provider": "gemini",
            "model": os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            "multimodal": True,
        }
    if (forced in ("auto", "groq")) and groq_key:
        return {
            "enabled": True,
            "provider": "groq",
            "model": os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b"),
            "multimodal": False,
        }
    if (forced in ("auto", "openai")) and openai_key:
        return {
            "enabled": True,
            "provider": "openai",
            "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            "multimodal": True,
        }

    return {"enabled": False, "provider": "local", "model": "Scikit-learn TF-IDF + LogisticRegression", "multimodal": False}


def _call_gemini(prompt: str, system_instruction: str = "", image_path: str = None, json_mode: bool = False) -> str:
    api_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

    # Prefer official google-genai SDK if installed
    try:
        from google import genai
        from google.genai import types
        from PIL import Image

        client = genai.Client(api_key=api_key)
        contents = [prompt]
        if image_path and os.path.exists(image_path):
            contents.append(Image.open(image_path))

        cfg_kwargs = {}
        if system_instruction:
            cfg_kwargs["system_instruction"] = system_instruction
        if json_mode:
            cfg_kwargs["response_mime_type"] = "application/json"

        resp = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(**cfg_kwargs) if cfg_kwargs else None,
        )
        return (resp.text or "").strip()
    except ImportError:
        # Lightweight REST fallback if google-genai is not installed
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        parts = [{"text": f"{system_instruction}\n\n{prompt}" if system_instruction else prompt}]
        if image_path and os.path.exists(image_path):
            with open(image_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": b64}})
        payload = {"contents": [{"parts": parts}]}
        if json_mode:
            payload["generationConfig"] = {"responseMimeType": "application/json"}
        r = requests.post(url, json=payload, timeout=20)
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()


def _call_openai_compat(base_url: str, api_key: str, model: str, prompt: str, system_instruction: str = "", json_mode: bool = False) -> str:
    messages = []
    if system_instruction:
        messages.append({"role": "system", "content": system_instruction})
    messages.append({"role": "user", "content": prompt})

    payload = {"model": model, "messages": messages, "temperature": 0.2}
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    r = requests.post(
        base_url,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
        timeout=20,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()


def call_llm(prompt: str, system_instruction: str = "", image_path: str = None, json_mode: bool = False) -> str | None:
    """Invoke the configured LLM provider. Returns None if disabled or on error."""
    status = get_llm_status()
    if not status["enabled"]:
        return None
    try:
        if status["provider"] == "gemini":
            return _call_gemini(prompt, system_instruction, image_path=image_path, json_mode=json_mode)
        if status["provider"] == "groq":
            return _call_openai_compat(
                "https://api.groq.com/openai/v1/chat/completions",
                os.environ["GROQ_API_KEY"].strip(),
                status["model"],
                prompt,
                system_instruction,
                json_mode=json_mode,
            )
        if status["provider"] == "openai":
            return _call_openai_compat(
                "https://api.openai.com/v1/chat/completions",
                os.environ["OPENAI_API_KEY"].strip(),
                status["model"],
                prompt,
                system_instruction,
                json_mode=json_mode,
            )
    except Exception:
        return None
    return None


def _extract_json(text: str) -> dict | None:
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{[\s\S]*\}", text)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


def analyze_grievance_with_llm(title: str, description: str, location_text: str, image_path: str = None) -> dict | None:
    """Use LLM (and Vision if Gemini + image) to classify, prioritize, verify authenticity, and summarize."""
    dept_list = list(DEPARTMENTS.keys())
    sys_prompt = (
        "You are an AI Government Grievance Triage & Forensics Officer. "
        "Return ONLY valid JSON with keys: department, priority, priority_score, sentiment_label, "
        "is_likely_fake, fake_reason, image_matches_complaint, ai_summary, recommended_action. "
        f"department MUST be one of: {dept_list}. "
        "priority MUST be one of: ['Critical', 'High', 'Medium', 'Low']. "
        "priority_score is integer 10-100. is_likely_fake is boolean. image_matches_complaint is boolean or null."
    )
    user_prompt = (
        f"Title: {title}\n"
        f"Description: {description}\n"
        f"Location: {location_text}\n"
        f"Image Attached: {'Yes (inspect visually to verify if it matches the civic issue and is not a meme/irrelevant/fake image)' if image_path else 'No'}"
    )
    raw = call_llm(user_prompt, system_instruction=sys_prompt, image_path=image_path, json_mode=True)
    parsed = _extract_json(raw)
    if not parsed or parsed.get("department") not in DEPARTMENTS:
        return None
    return parsed


def draft_officer_response_with_llm(ticket: dict) -> dict:
    """Draft a formal, empathetic government resolution response for an officer."""
    status = get_llm_status()
    sys_prompt = (
        "You are a senior municipal officer drafting a concise, polite, official citizen response "
        "(3-4 sentences max) for a government grievance portal. Include the Ticket ID, action taken or scheduled, "
        "and next steps. Do not use placeholders like [Your Name]."
    )
    user_prompt = (
        f"Ticket ID: {ticket['ticket_id']}\n"
        f"Citizen: {ticket['citizen_name']}\n"
        f"Title: {ticket['title']}\n"
        f"Description: {ticket['description']}\n"
        f"Location: {ticket['location_text']}\n"
        f"Department: {ticket['department']}\n"
        f"Assigned Officer: {ticket['assigned_officer']}\n"
        f"Current Status: {ticket['status']}\n"
        f"Priority: {ticket['priority']} (SLA: {ticket['sla_hours']}h)"
    )
    reply = call_llm(user_prompt, system_instruction=sys_prompt)
    if reply:
        return {"draft": reply, "engine": f"{status['provider'].upper()} ({status['model']})"}

    # Clean deterministic fallback when no API key is configured
    fallback = (
        f"Dear {ticket['citizen_name']}, regarding your grievance {ticket['ticket_id']} "
        f"({ticket['title']} at {ticket['location_text']}), our field team from {ticket['department']} "
        f"has inspected the site and initiated corrective action under our {ticket['sla_hours']}-hour SLA. "
        f"We will notify you immediately upon final completion. — {ticket['assigned_officer']}"
    )
    return {"draft": fallback, "engine": "Local Template Fallback (Set GEMINI_API_KEY or GROQ_API_KEY in .env for Live LLM)"}


def generate_executive_briefing(gov: dict, summary: dict) -> dict:
    """Generate an LLM-powered executive governance briefing for municipal administrators."""
    status = get_llm_status()
    sys_prompt = "You are a Chief Smart-City Policy Advisor. Write a crisp 3-bullet executive briefing for the Municipal Commissioner."
    user_prompt = (
        f"City Governance Index: {gov['city_governance_index']}/100\n"
        f"Total Complaints: {summary['total']}, Resolved: {summary['resolved']} ({summary['resolution_rate']}%)\n"
        f"Duplicates Caught: {summary['duplicates_caught']}, Fake Flagged: {summary['fake_flagged']}, Escalated: {summary['escalated']}\n"
        f"Top Department: {gov['top_department']['department']} ({gov['top_department']['governance_score']}/100)\n"
        f"Lowest Department: {gov['bottom_department']['department']} ({gov['bottom_department']['governance_score']}/100, {gov['bottom_department']['escalated']} escalated)"
    )
    reply = call_llm(user_prompt, system_instruction=sys_prompt)
    if reply:
        return {"briefing": reply, "engine": f"{status['provider'].upper()} ({status['model']})"}
    return {"briefing": None, "engine": "Local Scikit-learn Engine"}
