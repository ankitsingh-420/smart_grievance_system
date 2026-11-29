# Smart Grievance Redressal & Fake Complaint Detection System (v8 — Next.js 16 + React 19 + Flask AI)

Full-stack architecture pairing a **Next.js 16 (App Router) + React 19** frontend with a **Python Flask + SQLite + Scikit-learn ML + Live LLM (Gemini / Groq / OpenAI)** backend.

## Architecture
- `frontend/` — Next.js 16 + React 19 App Router UI (10 pages, `AuthContext`, `Navbar`, `ChatbotWidget`, Satyameva Jayate SVG emblem, 4K Indian Parliament background, Dark/Light mode, Voice AI Speech-to-Text, and `next.config.mjs` API proxy to Flask).
- `backend/` — Flask REST API, SQLite RBAC database, 3 trained Scikit-learn ML models, Pillow Image Forensics, Before/After AI QA Work Verifier, 30-Day Forecaster, and Live LLM client.

## Quick Start (2 Terminals in PowerShell)

### Terminal 1 — Start Flask AI Backend (Port 5000)
```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env    # Optional: add GEMINI_API_KEY or GROQ_API_KEY
python app.py
```

### Terminal 2 — Start Next.js + React Frontend (Port 3000)
```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** in your browser! All `/api/*` and `/uploads/*` requests proxy seamlessly from Next.js (`3000`) to Flask (`5000`).
