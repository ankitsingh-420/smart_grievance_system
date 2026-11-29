# Smart Grievance Redressal & Fake Complaint Detection System (v5 — Live LLM API + Scikit-learn + RBAC)

An enterprise-style, role-based e-Governance portal combining **Live LLM APIs (Google Gemini / Groq / OpenAI)** with a **local Scikit-learn ML + Pillow Image Forensics fallback** so it works both online with frontier LLMs and offline with zero crashes.

## Live LLM Features (Activated Automatically via `.env`)
1. **Multimodal Grievance Triage & Vision Fake Detection**: Using Google Gemini (`google-genai` SDK), the system reads the complaint AND visually inspects the uploaded photo to verify whether the image genuinely matches the civic issue.
2. **Database-Grounded Citizen AI Chatbot**: Answers citizen questions naturally in English or Hinglish while pulling live ticket status from SQLite.
3. **One-Click AI Draft Officer Reply**: On `/dashboard`, officers can click **AI Draft Reply** to generate a formal, empathetic government response tailored to any ticket.
4. **Executive Governance Briefing**: Summarizes city-wide department rankings and SLA bottlenecks for the Municipal Commissioner.

## Quick Setup (Windows / macOS / Linux)
```powershell
cd smart-grievance-system
python -m venv .venv
.venv\Scripts\activate        # Windows PowerShell
pip install -r requirements.txt
```

### Enable Live LLM API (Recommended — Free Tier Available)
1. Copy `.env.example` to `.env`:
   ```powershell
   copy .env.example .env
   ```
2. Open `.env` and paste **any one** API key:
   - **Google Gemini (Recommended for Vision + Text):** Get a free key at `https://aistudio.google.com/apikey` and set `GEMINI_API_KEY=your_key_here`
   - **Groq (Ultra-Fast):** Get a free key at `https://console.groq.com/keys` and set `GROQ_API_KEY=your_key_here`
   - **OpenAI:** Set `OPENAI_API_KEY=your_key_here`

3. Start the server:
   ```powershell
   python app.py
   ```
Open **http://127.0.0.1:5000** — check the footer to confirm `LIVE LLM` is active, and visit `/login` for 1-click Citizen, Officer, and Chief Admin demo accounts.
