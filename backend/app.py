import json
import os
import uuid
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, flash, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import config
from database.db import (
    init_db, get_db, generate_ticket_id, add_timeline_event,
    check_and_escalate_slas, compute_department_governance,
    get_all_departments, get_departments_list, compute_regional_governance, resolve_district_officer,
    create_notification, get_user_notifications,
)
from india_hierarchy import INDIA_REGIONS, get_hierarchy_summary
from ai_engine import (
    classify_and_route, analyze_sentiment_and_priority, detect_duplicates,
    analyze_authenticity, compute_dhash, get_chatbot_response, load_model_metrics,
    get_llm_status, analyze_grievance_with_llm, draft_officer_response_with_llm,
    generate_executive_briefing, verify_work_closure, generate_complaint_forecast,
    predict_sla_risks, answer_copilot_query,
)

app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["UPLOAD_FOLDER"] = config.UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH

os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)
init_db()

INTAKE_CHANNELS = [
    "Citizen Portal", "Mobile Application", "WhatsApp", "24x7 Call Center",
    "Social Media", "Newspaper Report", "Email", "Manual Registration",
]


def _normalize_phone(phone: str) -> str:
    return "".join(ch for ch in (phone or "") if ch.isdigit())[-10:]


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in config.ALLOWED_EXTENSIONS


def row_to_dict(row) -> dict:
    d = dict(row)
    for field in ("matched_keywords", "extracted_entities", "forensic_flags", "image_forensics"):
        if d.get(field) and isinstance(d[field], str):
            try:
                d[field] = json.loads(d[field])
            except Exception:
                pass
    return d


def get_current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    conn = get_db()
    user = conn.execute(
        "SELECT id, full_name, email, phone, role, department, state_ut, district, created_at FROM users WHERE id = ? AND is_active = 1",
        (uid,),
    ).fetchone()
    conn.close()
    return dict(user) if user else None


@app.context_processor
def inject_user():
    return {"current_user": get_current_user(), "llm_status": get_llm_status()}


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not get_current_user():
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required. Please sign in."}), 401
            flash("Please sign in to access that page.", "warn")
            return redirect(url_for("login_page", next=request.path))
        return f(*args, **kwargs)
    return wrapper


def roles_required(*roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required. Please sign in."}), 401
                flash("Please sign in with an authorized account.", "warn")
                return redirect(url_for("login_page", next=request.path))
            if user["role"] not in roles:
                if request.path.startswith("/api/"):
                    return jsonify({"error": f"Forbidden: requires role {', '.join(roles)}."}), 403
                flash(f"Access denied. Your role ({user['role'].title()}) cannot access that section.", "danger")
                return redirect(url_for("index"))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ==================== AUTH ROUTES ====================

@app.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE lower(email) = ? AND is_active = 1", (email,)).fetchone()
        conn.close()
        if not user or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password. Try one of the demo accounts below.", "danger")
            return render_template("login.html")

        session["user_id"] = user["id"]
        session["role"] = user["role"]
        flash(f"Welcome back, {user['full_name']}!", "success")
        next_url = request.args.get("next") or request.form.get("next")
        if next_url and next_url.startswith("/"):
            return redirect(next_url)
        if user["role"] == "admin":
            return redirect(url_for("governance_page"))
        if user["role"] == "officer":
            return redirect(url_for("dashboard_page"))
        return redirect(url_for("my_grievances_page"))
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register_page():
    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""
        if not full_name or not email or len(password) < 6:
            flash("Full name, valid email, and a password of at least 6 characters are required.", "danger")
            return render_template("register.html")
        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")
        state_ut = (request.form.get("state_ut") or "Punjab").strip()
        if state_ut not in INDIA_REGIONS:
            state_ut = "Punjab"
        district = (request.form.get("district") or INDIA_REGIONS[state_ut]["districts"][0]).strip()
        norm_phone = _normalize_phone(phone)
        conn = get_db()
        if conn.execute("SELECT id FROM users WHERE lower(email) = ?", (email,)).fetchone():
            conn.close()
            flash("An account with this email already exists. Please sign in.", "warn")
            return redirect(url_for("login_page"))
        if norm_phone:
            existing_phones = conn.execute("SELECT phone FROM users WHERE phone IS NOT NULL AND phone != ''").fetchall()
            if any(_normalize_phone(r["phone"]) == norm_phone for r in existing_phones):
                conn.close()
                flash("This phone number is already registered with another account.", "warn")
                return render_template("register.html")
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur = conn.execute(
            "INSERT INTO users (full_name, email, phone, password_hash, role, department, state_ut, district, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (full_name, email, phone, generate_password_hash(password), "citizen", None, state_ut, district, now_str),
        )
        conn.commit()
        uid = cur.lastrowid
        conn.close()
        session["user_id"] = uid
        session["role"] = "citizen"
        flash("Account created successfully! Welcome to SmartGrievance AI.", "success")
        return redirect(url_for("my_grievances_page"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out securely.", "info")
    return redirect(url_for("index"))


# ==================== WEB PAGES ====================

@app.route("/")
def index():
    conn = get_db()
    check_and_escalate_slas(conn)
    stats = {
        "total": conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0],
        "resolved": conn.execute("SELECT COUNT(*) FROM complaints WHERE status IN ('Resolved', 'Closed')").fetchone()[0],
        "duplicates_caught": conn.execute("SELECT COUNT(*) FROM complaints WHERE is_duplicate = 1").fetchone()[0],
        "fake_flagged": conn.execute("SELECT COUNT(*) FROM complaints WHERE fake_risk_level = 'High' OR status LIKE '%Fake%'").fetchone()[0],
        "escalated": conn.execute("SELECT COUNT(*) FROM complaints WHERE is_escalated = 1").fetchone()[0],
    }
    gov = compute_department_governance(conn)
    recent = [row_to_dict(r) for r in conn.execute("SELECT * FROM complaints ORDER BY created_at DESC LIMIT 5").fetchall()]
    conn.close()
    return render_template("index.html", stats=stats, recent=recent, gov=gov)


@app.route("/submit")
@login_required
def submit_page():
    return render_template("submit.html", channels=INTAKE_CHANNELS)


@app.route("/my-grievances")
@roles_required("citizen", "state_admin", "admin")
def my_grievances_page():
    user = get_current_user()
    conn = get_db()
    check_and_escalate_slas(conn)
    rows = [
        row_to_dict(r)
        for r in conn.execute(
            "SELECT * FROM complaints WHERE user_id = ? OR lower(citizen_contact) = ? ORDER BY created_at DESC",
            (user["id"], user["email"].lower()),
        ).fetchall()
    ]
    conn.close()
    return render_template("my_grievances.html", complaints=rows)


@app.route("/track")
def track_page():
    return render_template("track.html", initial_ticket_id=request.args.get("ticket_id", "").strip().upper())


@app.route("/dashboard")
@roles_required("officer", "state_admin", "admin")
def dashboard_page():
    user = get_current_user()
    conn = get_db()
    all_depts = list(get_all_departments(conn).keys())
    conn.close()
    depts = all_depts if user["role"] == "admin" else [user["department"]]
    return render_template("dashboard.html", departments=depts, all_departments=all_depts)


@app.route("/intelligence")
@roles_required("officer", "state_admin", "admin")
def intelligence_page():
    conn = get_db()
    alerts = [dict(r) for r in conn.execute("SELECT * FROM social_alerts ORDER BY id DESC").fetchall()]
    long_term = [row_to_dict(r) for r in conn.execute("SELECT * FROM complaints WHERE is_long_term = 1 ORDER BY updated_at DESC").fetchall()]
    conn.close()
    return render_template("intelligence.html", alerts=alerts, long_term=long_term)


@app.route("/governance")
def governance_page():
    user = get_current_user()
    conn = get_db()
    gov = compute_department_governance(conn)
    officers = []
    if user and user["role"] == "admin":
        officers = [
            dict(u)
            for u in conn.execute(
                "SELECT id, full_name, email, phone, role, department, created_at FROM users WHERE role IN ('officer', 'admin') ORDER BY role, department"
            ).fetchall()
        ]
    conn.close()
    conn2 = get_db()
    live_dept_names = list(get_all_departments(conn2).keys())
    conn2.close()
    return render_template("governance.html", gov=gov, officers=officers, departments=live_dept_names)


@app.route("/analytics")
@roles_required("officer", "state_admin", "admin")
def analytics_page():
    return render_template("analytics.html")


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ==================== REST API ====================

def _create_complaint_internal(conn, user, citizen_name, citizen_contact, channel, title, description, location_text, latitude, longitude, image_filename, image_path, image_dhash, is_long_term=0, state_ut='Punjab', district='Amritsar'):
    existing = [dict(r) for r in conn.execute("SELECT * FROM complaints ORDER BY created_at DESC LIMIT 100").fetchall()]
    sent_res = analyze_sentiment_and_priority(title, description)
    route_res = classify_and_route(title, description, location_text, priority=sent_res["priority"])
    dup_res = detect_duplicates(title, description, route_res["department"], latitude, longitude, image_dhash, existing)
    auth_res = analyze_authenticity(title, description, citizen_contact, image_path, image_dhash, existing, latitude, longitude)

    ai_summary = f"{route_res['subcategory']} reported at {location_text} ({sent_res['priority']} priority)."
    llm_res = analyze_grievance_with_llm(title, description, location_text, image_path=image_path)
    if llm_res:
        llm_dept = llm_res["department"]
        dept_info = config.DEPARTMENTS[llm_dept]
        route_res["department"] = llm_dept
        route_res["assigned_officer"] = dept_info["officer"]
        route_res["zonal_office"] = f"{dept_info['zonal_office']} ({route_res['entities']['ward']})"
        route_res["confidence"] = 0.96
        if llm_res.get("ai_summary"):
            ai_summary = llm_res["ai_summary"]
        if llm_res.get("priority") in config.PRIORITY_SLA_HOURS:
            sent_res["priority"] = llm_res["priority"]
            sent_res["priority_score"] = int(llm_res.get("priority_score") or sent_res["priority_score"])
            sent_res["sentiment_label"] = llm_res.get("sentiment_label") or sent_res["sentiment_label"]
            route_res["sla_hours"] = config.PRIORITY_SLA_HOURS[sent_res["priority"]]
        if llm_res.get("is_likely_fake"):
            auth_res["authenticity_score"] = min(auth_res["authenticity_score"], 30)
            auth_res["fake_risk_level"] = "High"
            auth_res["forensic_flags"].append(f"LLM Semantic Fake Alert: {llm_res.get('fake_reason') or 'Flagged as non-genuine'}")
        if image_path and llm_res.get("image_matches_complaint") is False:
            auth_res["authenticity_score"] = min(auth_res["authenticity_score"], 35)
            auth_res["fake_risk_level"] = "High"
            auth_res["forensic_flags"].append("Multimodal Vision Alert: Uploaded photo does not match the described civic issue.")

    region_meta = INDIA_REGIONS.get(state_ut, INDIA_REGIONS['Punjab'])
    region_type = region_meta['type']
    dist_officer, dist_zonal = resolve_district_officer(conn, route_res["department"], state_ut, district)
    route_res["assigned_officer"] = dist_officer
    route_res["zonal_office"] = dist_zonal
    status = "Flagged (Fake Risk)" if auth_res["fake_risk_level"] == "High" else ("Duplicate Alert" if dup_res["is_duplicate"] else "Assigned")
    ticket_id = generate_ticket_id(conn)
    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
    sla_deadline = (now + timedelta(hours=route_res["sla_hours"])).strftime("%Y-%m-%d %H:%M:%S")
    milestone = "Site Survey & Cost Estimation (Phase 1 of 3)" if is_long_term else None

    conn.execute(
        """
        INSERT INTO complaints (
            ticket_id, user_id, citizen_name, citizen_contact, channel, title, description, ai_summary, state_ut, region_type, district, location_text,
            latitude, longitude, image_filename, image_hash, after_image_filename,
            department, subcategory, zonal_office, assigned_officer, ai_confidence,
            matched_keywords, extracted_entities,
            priority, priority_score, sentiment_score, sentiment_label,
            is_duplicate, duplicate_score, duplicate_of,
            authenticity_score, fake_risk_level, forensic_flags, image_forensics,
            status, sla_hours, sla_deadline, is_escalated, resolution_notes,
            is_long_term, project_progress, project_milestone, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,'',?,?,?,?,?)
        """,
        (ticket_id, user["id"] if user else None, citizen_name, citizen_contact, channel, title, description, ai_summary, state_ut, region_type, district, location_text,
         latitude, longitude, image_filename, image_dhash or None,
         route_res["department"], route_res["subcategory"], route_res["zonal_office"],
         route_res["assigned_officer"], route_res["confidence"],
         json.dumps(route_res["matched_keywords"]), json.dumps(route_res["entities"]),
         sent_res["priority"], sent_res["priority_score"], sent_res["sentiment_score"], sent_res["sentiment_label"],
         1 if dup_res["is_duplicate"] else 0, dup_res["duplicate_score"], dup_res["duplicate_of"],
         auth_res["authenticity_score"], auth_res["fake_risk_level"],
         json.dumps(auth_res["forensic_flags"]), json.dumps(auth_res["image_forensics"]),
         status, route_res["sla_hours"], sla_deadline,
         1 if is_long_term else 0, 10 if is_long_term else 0, milestone, now_str, now_str),
    )

    add_timeline_event(conn, ticket_id, f"Submitted ({channel})", citizen_name, f"Grievance registered via {channel}.", now_str)
    add_timeline_event(conn, ticket_id, "AI Analysis & Auto-Routing", "AI Governance Engine",
                       f"Categorized as {route_res['department']} ({int(route_res['confidence']*100)}% conf) | Priority: {sent_res['priority']} | Authenticity: {auth_res['authenticity_score']}/100. Routed to {route_res['assigned_officer']} (SLA: {route_res['sla_hours']}h).", now_str)
    if dup_res["is_duplicate"]:
        add_timeline_event(conn, ticket_id, "Duplicate Alert", "AI Deduplication Engine",
                           f"Matched existing ticket {dup_res['duplicate_of']} with {dup_res['duplicate_score']}% similarity.", now_str)
    if auth_res["fake_risk_level"] == "High":
        add_timeline_event(conn, ticket_id, "Fake / Manipulation Alert", "AI Forensics Engine",
                           "Quarantined for officer verification: " + "; ".join(auth_res["forensic_flags"]), now_str)

    # Automatic Query Notifications for Citizen, District Officer, and State/UT Admin
    if user and user.get("id"):
        create_notification(
            conn,
            f"Grievance Registered ({ticket_id})",
            f"Routed to {route_res['department']} ({district}, {state_ut}) | Priority: {sent_res['priority']} | SLA: {route_res['sla_hours']}h.",
            notif_type="success" if status != "Flagged (Fake Risk)" else "warning",
            ticket_id=ticket_id,
            user_id=user["id"],
        )
    create_notification(
        conn,
        f"New {sent_res['priority']} Grievance ({ticket_id})",
        f"{title[:75]} — {district}, {state_ut}. Assigned to your department queue.",
        notif_type="alert" if sent_res["priority"] in ("Critical", "High") else "info",
        ticket_id=ticket_id,
        target_role="officer",
        target_department=route_res["department"],
        target_state_ut=state_ut,
        target_district=district,
    )
    if sent_res["priority"] == "Critical" or auth_res["fake_risk_level"] == "High":
        create_notification(
            conn,
            f"Priority / Risk Alert ({ticket_id})",
            f"{route_res['department']} in {district}, {state_ut} — Status: {status}.",
            notif_type="alert",
            ticket_id=ticket_id,
            target_role="state_admin",
            target_state_ut=state_ut,
        )

    conn.commit()
    created = row_to_dict(conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id,)).fetchone())
    return created, {"classification": route_res, "sentiment": sent_res, "duplicate": dup_res, "authenticity": auth_res}


@app.route("/api/complaints", methods=["GET"])
@roles_required("officer", "state_admin", "admin")
def api_list_complaints():
    user = get_current_user()
    conn = get_db()
    check_and_escalate_slas(conn)
    query, params = "SELECT * FROM complaints WHERE 1=1", []
    if user["role"] == "officer":
        if user.get("department"):
            query += " AND department = ?"
            params.append(user["department"])
        if user.get("state_ut"):
            query += " AND state_ut = ?"
            params.append(user["state_ut"])
        if user.get("district"):
            query += " AND district = ?"
            params.append(user["district"])
    elif user["role"] == "state_admin" and user.get("state_ut"):
        query += " AND state_ut = ?"
        params.append(user["state_ut"])
        dept = request.args.get("department", "").strip()
        if dept:
            query += " AND department = ?"
            params.append(dept)
    else:
        dept = request.args.get("department", "").strip()
        if dept:
            query += " AND department = ?"
            params.append(dept)
        st = request.args.get("state_ut", "").strip()
        if st:
            query += " AND state_ut = ?"
            params.append(st)

    dist = request.args.get("district", "").strip()
    if dist:
        query += " AND district = ?"
        params.append(dist)

    for col, key in [("status", "status"), ("priority", "priority"), ("fake_risk_level", "risk"), ("channel", "channel")]:
        val = request.args.get(key, "").strip()
        if val:
            query += f" AND {col} = ?"
            params.append(val)
    q = request.args.get("q", "").strip()
    if q:
        query += " AND (ticket_id LIKE ? OR title LIKE ? OR description LIKE ? OR location_text LIKE ?)"
        params.extend([f"%{q}%"] * 4)

    rows = [row_to_dict(r) for r in conn.execute(query + " ORDER BY created_at DESC", params).fetchall()]
    sla_risks = {r["ticket_id"]: r for r in predict_sla_risks(rows)}
    for r in rows:
        r["sla_risk"] = sla_risks.get(r["ticket_id"])
    conn.close()
    return jsonify({"complaints": rows, "count": len(rows)})


@app.route("/api/complaints", methods=["POST"])
@login_required
def api_create_complaint():
    user = get_current_user()
    data = request.get_json(silent=True) if request.is_json else request.form
    citizen_name = (data.get("citizen_name") or user["full_name"]).strip()
    citizen_contact = (data.get("citizen_contact") or user["email"]).strip()
    channel = (data.get("channel") or "Citizen Portal").strip()
    if channel not in INTAKE_CHANNELS:
        channel = "Citizen Portal"
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    location_text = (data.get("location_text") or "").strip()
    is_long_term = 1 if str(data.get("is_long_term", "")).lower() in ("1", "true", "on", "yes") else 0
    state_ut = (data.get("state_ut") or user.get("state_ut") or "Punjab").strip()
    if state_ut not in INDIA_REGIONS:
        state_ut = "Punjab"
    district = (data.get("district") or user.get("district") or INDIA_REGIONS[state_ut]["districts"][0]).strip()
    if not citizen_name or not title or not description or not location_text:
        return jsonify({"error": "Citizen name, title, description, and location are required."}), 400

    try:
        latitude = float(data.get("latitude")) if data.get("latitude") not in (None, "") else None
        longitude = float(data.get("longitude")) if data.get("longitude") not in (None, "") else None
    except ValueError:
        latitude, longitude = None, None

    image_filename, image_path, image_dhash = None, None, ""
    if "image" in request.files:
        file = request.files["image"]
        if file and file.filename:
            if not allowed_file(file.filename):
                return jsonify({"error": "Unsupported image format. Allowed: PNG, JPG, JPEG, WEBP."}), 400
            image_filename = f"{uuid.uuid4().hex[:12]}_{secure_filename(file.filename)}"
            image_path = os.path.join(app.config["UPLOAD_FOLDER"], image_filename)
            file.save(image_path)
            image_dhash = compute_dhash(image_path)

    conn = get_db()
    created, ai_report = _create_complaint_internal(
        conn, user, citizen_name, citizen_contact, channel, title, description,
        location_text, latitude, longitude, image_filename, image_path, image_dhash, is_long_term, state_ut=state_ut, district=district
    )
    conn.close()
    return jsonify({"message": "Grievance submitted and processed by AI successfully.", "ticket": created, "ai_report": ai_report}), 201


@app.route("/api/complaints/<ticket_id>", methods=["GET"])
def api_get_complaint(ticket_id):
    conn = get_db()
    check_and_escalate_slas(conn)
    row = conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id.upper(),)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": f"Ticket {ticket_id} not found."}), 404
    timeline = [dict(t) for t in conn.execute("SELECT * FROM ticket_timeline WHERE ticket_id = ? ORDER BY id ASC", (ticket_id.upper(),)).fetchall()]
    conn.close()
    return jsonify({"ticket": row_to_dict(row), "timeline": timeline})


@app.route("/api/complaints/<ticket_id>/status", methods=["PATCH", "POST"])
@roles_required("officer", "state_admin", "admin")
def api_update_status(ticket_id):
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip()
    notes = (data.get("notes") or "").strip()
    valid = {
        "Submitted", "Assigned", "Field Inspection", "In Progress",
        "Supervisory Verification", "Quality Check", "Escalated",
        "Resolved", "Closed", "Reopened", "Merged Duplicate", "Rejected (Fake)", "Flagged (Fake Risk)"
    }
    if new_status not in valid:
        return jsonify({"error": "Invalid status value."}), 400

    conn = get_db()
    row = conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id.upper(),)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Ticket not found."}), 404
    if user["role"] == "officer" and row["department"] != user["department"]:
        conn.close()
        return jsonify({"error": "Forbidden: You can only update tickets assigned to your department."}), 403

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    is_esc = 1 if new_status == "Escalated" else (0 if new_status in ("Resolved", "Closed") else row["is_escalated"])
    actor = f"{user['full_name']} ({user['role'].title()})"
    conn.execute("UPDATE complaints SET status=?, resolution_notes=?, is_escalated=?, updated_at=? WHERE ticket_id=?",
                 (new_status, notes or row["resolution_notes"], is_esc, now_str, ticket_id.upper()))
    add_timeline_event(conn, ticket_id.upper(), f"Status -> {new_status}", actor, notes or f"Status updated to {new_status}.", now_str)
    if row["user_id"]:
        create_notification(
            conn,
            f"Update on {ticket_id.upper()}: {new_status}",
            notes or f"Your grievance status was updated to {new_status} by {actor}.",
            notif_type="success" if new_status in ("Resolved", "Closed") else ("alert" if new_status == "Escalated" else "info"),
            ticket_id=ticket_id.upper(),
            user_id=row["user_id"],
        )
    conn.commit()
    updated = row_to_dict(conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id.upper(),)).fetchone())
    conn.close()
    return jsonify({"message": "Status updated.", "ticket": updated})


@app.route("/api/complaints/<ticket_id>/resolve-qa", methods=["POST"])
@roles_required("officer", "state_admin", "admin")
def api_resolve_with_qa(ticket_id):
    """Resolve ticket with optional After-Work Photo and run AI Quality Assurance verification."""
    user = get_current_user()
    conn = get_db()
    row = conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id.upper(),)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Ticket not found."}), 404
    if user["role"] == "officer" and row["department"] != user["department"]:
        conn.close()
        return jsonify({"error": "Forbidden: department mismatch."}), 403

    notes = (request.form.get("notes") or "").strip()
    if not notes:
        conn.close()
        return jsonify({"error": "Resolution remarks are required for AI Quality Assurance."}), 400

    after_filename, after_path = row["after_image_filename"], None
    if "after_image" in request.files:
        f = request.files["after_image"]
        if f and f.filename:
            if not allowed_file(f.filename):
                conn.close()
                return jsonify({"error": "Unsupported after-image format."}), 400
            after_filename = f"after_{uuid.uuid4().hex[:10]}_{secure_filename(f.filename)}"
            after_path = os.path.join(app.config["UPLOAD_FOLDER"], after_filename)
            f.save(after_path)

    before_path = os.path.join(app.config["UPLOAD_FOLDER"], row["image_filename"]) if row["image_filename"] else None
    qa = verify_work_closure(dict(row), notes, before_img_path=before_path, after_img_path=after_path)

    # If AI QA flags a suspicious closure, route to Quality Check instead of straight Resolved
    final_status = "Resolved" if qa["qa_score"] >= 55 else "Quality Check"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """
        UPDATE complaints
        SET status=?, resolution_notes=?, after_image_filename=?, qa_score=?, qa_status=?, qa_notes=?,
            is_escalated=0, project_progress=CASE WHEN is_long_term=1 THEN 100 ELSE project_progress END, updated_at=?
        WHERE ticket_id=?
        """,
        (final_status, notes, after_filename, qa["qa_score"], qa["qa_status"], qa["qa_notes"], now_str, ticket_id.upper()),
    )
    add_timeline_event(
        conn, ticket_id.upper(), f"AI Work Verification ({qa['qa_score']}/100)", f"{user['full_name']} + AI QA Auditor",
        f"Status -> {final_status} | {qa['qa_status']} | {qa['image_verdict']}. Notes: {notes}", now_str,
    )
    if row["user_id"]:
        create_notification(
            conn,
            f"Grievance {final_status} ({ticket_id.upper()})",
            f"AI QA Score: {qa['qa_score']}/100 ({qa['qa_status']}). Open tracker to Confirm & Close or Reopen.",
            notif_type="success" if final_status == "Resolved" else "warning",
            ticket_id=ticket_id.upper(),
            user_id=row["user_id"],
        )
    conn.commit()
    updated = row_to_dict(conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id.upper(),)).fetchone())
    conn.close()
    return jsonify({"message": f"Work verified by AI QA ({qa['qa_score']}/100 — {qa['qa_status']}).", "qa": qa, "ticket": updated})


@app.route("/api/complaints/<ticket_id>/reopen", methods=["POST"])
@login_required
def api_reopen_complaint(ticket_id):
    user = get_current_user()
    reason = ((request.get_json(silent=True) or {}).get("reason") or "Issue not satisfactorily resolved.").strip()
    conn = get_db()
    row = conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id.upper(),)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Ticket not found."}), 404
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "UPDATE complaints SET status='Reopened', reopen_count=COALESCE(reopen_count,0)+1, updated_at=? WHERE ticket_id=?",
        (now_str, ticket_id.upper()),
    )
    add_timeline_event(conn, ticket_id.upper(), "Citizen Reopened Ticket", user["full_name"], f"Reopened for supervisory audit. Reason: {reason}", now_str)
    create_notification(
        conn,
        f"Citizen Reopened {ticket_id.upper()}",
        f"{user['full_name']} reopened this ticket: {reason}",
        notif_type="alert",
        ticket_id=ticket_id.upper(),
        target_role="officer",
        target_department=row["department"],
        target_state_ut=row["state_ut"],
        target_district=row["district"],
    )
    if row["state_ut"]:
        create_notification(
            conn,
            f"Supervisory Audit Needed ({ticket_id.upper()})",
            f"Reopened by citizen in {row['district']}, {row['state_ut']}: {reason}",
            notif_type="warning",
            ticket_id=ticket_id.upper(),
            target_role="state_admin",
            target_state_ut=row["state_ut"],
        )
    conn.commit()
    conn.close()
    return jsonify({"message": "Ticket reopened and flagged for supervisory verification."})


@app.route("/api/complaints/<ticket_id>/confirm", methods=["POST"])
@login_required
def api_confirm_closure(ticket_id):
    user = get_current_user()
    conn = get_db()
    row = conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id.upper(),)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Ticket not found."}), 404
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE complaints SET status='Closed', updated_at=? WHERE ticket_id=?", (now_str, ticket_id.upper()))
    add_timeline_event(conn, ticket_id.upper(), "Citizen Confirmed & Closed", user["full_name"], "Citizen verified satisfactory completion and closed the ticket.", now_str)
    conn.commit()
    conn.close()
    return jsonify({"message": "Thank you! Ticket officially closed."})


@app.route("/api/complaints/<ticket_id>/progress", methods=["POST"])
@roles_required("officer", "state_admin", "admin")
def api_update_long_term_progress(ticket_id):
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    try:
        pct = max(0, min(100, int(data.get("progress", 0))))
    except Exception:
        return jsonify({"error": "Progress must be 0-100."}), 400
    milestone = (data.get("milestone") or f"Infrastructure work {pct}% complete").strip()
    conn = get_db()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "UPDATE complaints SET is_long_term=1, project_progress=?, project_milestone=?, updated_at=? WHERE ticket_id=?",
        (pct, milestone, now_str, ticket_id.upper()),
    )
    add_timeline_event(conn, ticket_id.upper(), f"Project Progress ({pct}%)", user["full_name"], f"Long-Term Work Update: {milestone}", now_str)
    conn.commit()
    conn.close()
    return jsonify({"message": f"Updated project progress to {pct}%."})


@app.route("/api/complaints/<ticket_id>/ai-draft", methods=["POST"])
@roles_required("officer", "state_admin", "admin")
def api_ai_draft_reply(ticket_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id.upper(),)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Ticket not found."}), 404
    return jsonify(draft_officer_response_with_llm(dict(row)))


@app.route("/api/complaints/<ticket_id>/reassign", methods=["POST"])
@roles_required("admin")
def api_reassign_department(ticket_id):
    user = get_current_user()
    new_dept = ((request.get_json(silent=True) or {}).get("department") or "").strip()
    conn = get_db()
    live_depts = get_all_departments(conn)
    if new_dept not in live_depts:
        conn.close()
        return jsonify({"error": "Invalid target department."}), 400
    row = conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id.upper(),)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Ticket not found."}), 404
    off_name, zonal_lbl = resolve_district_officer(conn, new_dept, row["state_ut"] or "Punjab", row["district"] or "Amritsar")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE complaints SET department=?, assigned_officer=?, zonal_office=?, updated_at=? WHERE ticket_id=?",
                 (new_dept, off_name, zonal_lbl, now_str, ticket_id.upper()))
    add_timeline_event(conn, ticket_id.upper(), "Department Reassigned", f"{user['full_name']} (Admin)",
                       f"Reassigned from {row['department']} to {new_dept} ({off_name}).", now_str)
    conn.commit()
    conn.close()
    return jsonify({"message": f"Ticket reassigned to {new_dept}."})


@app.route("/api/social-alerts", methods=["POST"])
@roles_required("officer", "state_admin", "admin")
def api_ingest_social_alert():
    """Ingest a social media post or news snippet, analyze via AI, and save to Media Intelligence feed."""
    data = request.get_json(silent=True) or {}
    platform = (data.get("source_platform") or "X / Twitter").strip()
    handle = (data.get("author_handle") or "@CivicFeed").strip()
    content = (data.get("content") or "").strip()
    if len(content) < 10:
        return jsonify({"error": "Please enter a social media post or news report (min 10 chars)."}), 400

    sent = analyze_sentiment_and_priority(content[:60], content)
    route = classify_and_route(content[:60], content, content, priority=sent["priority"])
    loc = route["entities"]["ward"]
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db()
    cur = conn.execute(
        "INSERT INTO social_alerts (source_platform, author_handle, content, detected_location, detected_department, sentiment_label, urgency, created_at) VALUES (?,?,?,?,?,?,?,?)",
        (platform, handle, content, loc, route["department"], sent["sentiment_label"], sent["priority"], now_str),
    )
    conn.commit()
    alert_id = cur.lastrowid
    conn.close()
    return jsonify({"message": "Media alert analyzed and ingested.", "id": alert_id, "department": route["department"], "urgency": sent["priority"]}), 201


@app.route("/api/social-alerts/<int:alert_id>/convert", methods=["POST"])
@roles_required("officer", "state_admin", "admin")
def api_convert_social_alert(alert_id):
    """Auto-create an official grievance ticket from a Social Media / Newspaper Intelligence alert."""
    user = get_current_user()
    conn = get_db()
    alert = conn.execute("SELECT * FROM social_alerts WHERE id = ?", (alert_id,)).fetchone()
    if not alert:
        conn.close()
        return jsonify({"error": "Alert not found."}), 404
    if alert["converted_ticket_id"]:
        conn.close()
        return jsonify({"error": f"Already converted to {alert['converted_ticket_id']}"}), 400

    channel = "Newspaper Report" if "Newspaper" in alert["source_platform"] else ("WhatsApp" if "WhatsApp" in alert["source_platform"] else "Social Media")
    title = alert["content"][:75] + ("..." if len(alert["content"]) > 75 else "")
    created, _ = _create_complaint_internal(
        conn, user, f"Media Monitor ({alert['author_handle']})", alert["author_handle"], channel,
        title, alert["content"], alert["detected_location"] or "Central Zone", 31.6340, 74.8723, None, None, "", 0
    )
    conn.execute("UPDATE social_alerts SET converted_ticket_id = ? WHERE id = ?", (created["ticket_id"], alert_id))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Auto-created grievance ticket {created['ticket_id']}!", "ticket_id": created["ticket_id"]})


@app.route("/api/copilot", methods=["POST"])
@roles_required("officer", "state_admin", "admin")
def api_governance_copilot():
    """Generative AI Governance Copilot answering executive natural-language queries."""
    question = ((request.get_json(silent=True) or {}).get("question") or "").strip()
    if not question:
        return jsonify({"error": "Please enter a governance question."}), 400
    conn = get_db()
    rows = [row_to_dict(r) for r in conn.execute("SELECT * FROM complaints").fetchall()]
    gov = compute_department_governance(conn)
    conn.close()
    forecast = generate_complaint_forecast(rows)
    sla_risks = predict_sla_risks(rows)
    return jsonify(answer_copilot_query(question, rows, gov, forecast, sla_risks))


@app.route("/api/admin/officers", methods=["POST"])
@roles_required("admin")
def api_create_officer():
    data = request.get_json(silent=True) or request.form
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    department = (data.get("department") or "").strip()
    role = (data.get("role") or "officer").strip().lower()
    if role not in ("officer", "state_admin", "admin"):
        role = "officer"
    state_ut = (data.get("state_ut") or "").strip() or None
    district = (data.get("district") or "").strip() or None
    password = data.get("password") or "officer123"
    conn = get_db()
    live_depts = get_all_departments(conn)
    if not full_name or not email or (role == "officer" and department not in live_depts):
        conn.close()
        return jsonify({"error": "Full name, valid email, and valid department are required."}), 400
    if conn.execute("SELECT id FROM users WHERE lower(email) = ?", (email,)).fetchone():
        conn.close()
        return jsonify({"error": "An account with this email already exists."}), 409
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO users (full_name, email, phone, password_hash, role, department, state_ut, district, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (full_name, email, phone, generate_password_hash(password), role, department if role == "officer" else None, state_ut if role != "admin" else None, district if role == "officer" else None, now_str),
    )
    conn.commit()
    conn.close()
    return jsonify({"message": f"Officer account created for {full_name} ({department})."}), 201


@app.route("/api/complaints/<ticket_id>/feedback", methods=["POST"])
@login_required
def api_submit_feedback(ticket_id):
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    try:
        rating = int(data.get("rating"))
        assert 1 <= rating <= 5
    except Exception:
        return jsonify({"error": "Rating must be 1 to 5."}), 400
    feedback = (data.get("feedback") or "").strip()
    conn = get_db()
    row = conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id.upper(),)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Ticket not found."}), 404
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE complaints SET citizen_rating=?, citizen_feedback=?, updated_at=? WHERE ticket_id=?",
                 (rating, feedback, now_str, ticket_id.upper()))
    add_timeline_event(conn, ticket_id.upper(), "Citizen Feedback", user["full_name"], f"Rated {rating}/5 stars. {feedback}", now_str)
    conn.commit()
    conn.close()
    return jsonify({"message": "Thank you for your feedback!"})


@app.route("/api/ai/preview", methods=["POST"])
def api_ai_preview():
    data = request.get_json(silent=True) or {}
    title, desc, loc = (data.get("title") or "").strip(), (data.get("description") or "").strip(), (data.get("location_text") or "").strip()
    if len(title) + len(desc) < 10:
        return jsonify({"ready": False})
    sent = analyze_sentiment_and_priority(title, desc)
    route = classify_and_route(title, desc, loc, priority=sent["priority"])
    return jsonify({"ready": True, "classification": route, "sentiment": sent})


@app.route("/api/chatbot", methods=["POST"])
def api_chatbot():
    msg = (request.get_json(silent=True) or {}).get("message", "")
    def lookup(tid):
        conn = get_db()
        r = conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (tid,)).fetchone()
        conn.close()
        return dict(r) if r else None
    return jsonify(get_chatbot_response(msg, lookup))


@app.route("/api/governance", methods=["GET"])
def api_governance():
    conn = get_db()
    gov = compute_department_governance(conn)
    conn.close()
    return jsonify(gov)


@app.route("/api/analytics", methods=["GET"])
@roles_required("officer", "state_admin", "admin")
def api_analytics():
    user = get_current_user()
    conn = get_db()
    check_and_escalate_slas(conn)

    req_state = request.args.get("state_ut", "").strip()
    req_district = request.args.get("district", "").strip()

    # Enforce RBAC scope on analytics too
    if user["role"] == "state_admin" and user.get("state_ut"):
        req_state = user["state_ut"]
    elif user["role"] == "officer":
        if user.get("state_ut"):
            req_state = user["state_ut"]
        if user.get("district"):
            req_district = user["district"]

    query, params = "SELECT * FROM complaints WHERE 1=1", []
    if req_state:
        query += " AND state_ut = ?"
        params.append(req_state)
    if req_district:
        query += " AND district = ?"
        params.append(req_district)

    rows = [row_to_dict(r) for r in conn.execute(query, params).fetchall()]
    gov = compute_department_governance(conn)
    conn.close()

    by_dept, by_status, by_channel, by_state, by_district = {}, {}, {}, {}, {}
    by_priority = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    by_risk = {"Low": 0, "Medium": 0, "High": 0}
    hotspots, ratings, qa_scores = [], [], []

    for r in rows:
        by_dept[r["department"]] = by_dept.get(r["department"], 0) + 1
        st_key = r.get("state_ut") or "Punjab"
        by_state[st_key] = by_state.get(st_key, 0) + 1
        dist_key = f"{r.get('district') or 'Other'}, {st_key}"
        by_district[dist_key] = by_district.get(dist_key, 0) + 1
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
        ch = r.get("channel") or "Citizen Portal"
        by_channel[ch] = by_channel.get(ch, 0) + 1
        if r["priority"] in by_priority: by_priority[r["priority"]] += 1
        if r["fake_risk_level"] in by_risk: by_risk[r["fake_risk_level"]] += 1
        if r.get("latitude") and r.get("longitude"):
            hotspots.append({"ticket_id": r["ticket_id"], "title": r["title"], "department": r["department"],
                             "priority": r["priority"], "status": r["status"], "lat": r["latitude"], "lng": r["longitude"]})
        if r.get("citizen_rating"): ratings.append(r["citizen_rating"])
        if r.get("qa_score") is not None: qa_scores.append(r["qa_score"])

    total = len(rows)
    resolved = sum(1 for r in rows if r["status"] in ("Resolved", "Closed"))
    dups = sum(1 for r in rows if r["is_duplicate"])
    fakes = sum(1 for r in rows if r["fake_risk_level"] == "High" or "Fake" in r["status"])
    escalated = sum(1 for r in rows if r["is_escalated"])
    reopened = sum(1 for r in rows if (r.get("reopen_count") or 0) > 0)
    forecast = generate_complaint_forecast(rows)
    sla_risks = predict_sla_risks(rows)

    summary = {
        "total": total, "resolved": resolved,
        "resolution_rate": round((resolved / total) * 100, 1) if total else 0,
        "duplicates_caught": dups, "fake_flagged": fakes, "escalated": escalated,
        "reopen_rate": round((reopened / total) * 100, 1) if total else 0,
        "avg_qa_score": round(sum(qa_scores) / len(qa_scores), 1) if qa_scores else 92.5,
        "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else 4.5,
    }
    return jsonify({
        "summary": summary,
        "by_department": by_dept, "by_status": by_status, "by_priority": by_priority,
        "by_risk": by_risk, "by_channel": by_channel, "by_state": by_state, "by_district": by_district,
        "applied_filters": {"state_ut": req_state, "district": req_district},
        "hotspots": hotspots,
        "forecast": forecast,
        "sla_risks": sla_risks,
        "ml_models": load_model_metrics(),
        "governance": gov,
        "llm_status": get_llm_status(),
        "executive_briefing": generate_executive_briefing(gov, summary),
        "predictive_insights": [
            f"Top Performing Department: {gov['top_department']['department']} (Score {gov['top_department']['governance_score']}/100, Grade {gov['top_department']['grade']}).",
            f"30-Day Forecast: Highest projected growth in {forecast['highest_growth_area']} — pre-allocate field crews.",
            f"Proactive SLA Monitor: {len(sla_risks)} active ticket(s) flagged at risk of breaching SLA.",
            f"AI Quality Assurance average closure verification score: {summary['avg_qa_score']}/100 (Reopen rate: {summary['reopen_rate']}%).",
        ],
    })




# ==================== NEXT.JS / REACT JSON API ENDPOINTS ====================

@app.route("/api/auth/me", methods=["GET"])
def api_auth_me():
    return jsonify({"user": get_current_user(), "llm_status": get_llm_status()})


@app.route("/api/auth/login", methods=["POST"])
def api_auth_login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return jsonify({"error": "Please enter both email address and password."}), 400
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE lower(email) = ?", (email,)).fetchone()
    conn.close()
    if not user:
        return jsonify({"error": "No account found with this email address. Please Sign Up first."}), 401
    if not user["is_active"]:
        return jsonify({"error": "This account has been suspended by an Administrator. Please contact support."}), 403
    if not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Incorrect password. Please try again."}), 401
    session["user_id"] = user["id"]
    session["role"] = user["role"]
    return jsonify({
        "message": f"Welcome back, {user['full_name']}!",
        "user": {
            "id": user["id"], "full_name": user["full_name"], "email": user["email"],
            "phone": user["phone"], "role": user["role"], "department": user["department"], "state_ut": user["state_ut"], "district": user["district"],
        },
    })


@app.route("/api/auth/register", methods=["POST"])
def api_auth_register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""
    state_ut = (data.get("state_ut") or "Punjab").strip()
    if state_ut not in INDIA_REGIONS:
        state_ut = "Punjab"
    district = (data.get("district") or INDIA_REGIONS[state_ut]["districts"][0]).strip()

    if not full_name or len(full_name) < 2:
        return jsonify({"error": "Please enter your full name (at least 2 characters).", "field": "full_name"}), 400
    if not email or "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"error": "Please enter a valid email address.", "field": "email"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long.", "field": "password"}), 400

    norm_phone = _normalize_phone(phone)
    if phone and len(norm_phone) < 10:
        return jsonify({"error": "Please enter a valid 10-digit mobile number.", "field": "phone"}), 400

    conn = get_db()
    if conn.execute("SELECT id FROM users WHERE lower(email) = ?", (email,)).fetchone():
        conn.close()
        return jsonify({"error": "An account with this email already exists. Please Sign In instead.", "field": "email"}), 409

    if norm_phone:
        existing_phones = conn.execute("SELECT phone FROM users WHERE phone IS NOT NULL AND phone != ''").fetchall()
        if any(_normalize_phone(r["phone"]) == norm_phone for r in existing_phones):
            conn.close()
            return jsonify({"error": "This phone number is already registered with another account.", "field": "phone"}), 409

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.execute(
        "INSERT INTO users (full_name, email, phone, password_hash, role, department, state_ut, district, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (full_name, email, phone, generate_password_hash(password), "citizen", None, state_ut, district, now_str),
    )
    conn.commit()
    uid = cur.lastrowid
    conn.close()
    session["user_id"] = uid
    session["role"] = "citizen"
    return jsonify({
        "message": "Citizen account created successfully!",
        "user": {
            "id": uid, "full_name": full_name, "email": email, "phone": phone,
            "role": "citizen", "department": None, "state_ut": state_ut, "district": district,
        },
    }), 201


@app.route("/api/auth/logout", methods=["POST"])
def api_auth_logout():
    session.clear()
    return jsonify({"message": "Signed out securely."})


@app.route("/api/public/overview", methods=["GET"])
def api_public_overview():
    conn = get_db()
    check_and_escalate_slas(conn)
    stats = {
        "total": conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0],
        "resolved": conn.execute("SELECT COUNT(*) FROM complaints WHERE status IN ('Resolved', 'Closed')").fetchone()[0],
        "duplicates_caught": conn.execute("SELECT COUNT(*) FROM complaints WHERE is_duplicate = 1").fetchone()[0],
        "fake_flagged": conn.execute("SELECT COUNT(*) FROM complaints WHERE fake_risk_level = 'High' OR status LIKE '%Fake%'").fetchone()[0],
        "escalated": conn.execute("SELECT COUNT(*) FROM complaints WHERE is_escalated = 1").fetchone()[0],
    }
    gov = compute_department_governance(conn)
    recent = [row_to_dict(r) for r in conn.execute("SELECT * FROM complaints ORDER BY created_at DESC LIMIT 6").fetchall()]
    conn.close()
    conn2 = get_db()
    live_dept_names = list(get_all_departments(conn2).keys())
    conn2.close()
    return jsonify({"stats": stats, "governance": gov, "recent": recent, "departments": live_dept_names, "channels": INTAKE_CHANNELS})


@app.route("/api/my-grievances", methods=["GET"])
@roles_required("citizen", "state_admin", "admin")
def api_my_grievances():
    user = get_current_user()
    conn = get_db()
    check_and_escalate_slas(conn)
    rows = [
        row_to_dict(r)
        for r in conn.execute(
            "SELECT * FROM complaints WHERE user_id = ? OR lower(citizen_contact) = ? ORDER BY created_at DESC",
            (user["id"], user["email"].lower()),
        ).fetchall()
    ]
    conn.close()
    return jsonify({"complaints": rows})


@app.route("/api/intelligence", methods=["GET"])
@roles_required("officer", "state_admin", "admin")
def api_intelligence_feed():
    conn = get_db()
    alerts = [dict(r) for r in conn.execute("SELECT * FROM social_alerts ORDER BY id DESC").fetchall()]
    long_term = [row_to_dict(r) for r in conn.execute("SELECT * FROM complaints WHERE is_long_term = 1 ORDER BY updated_at DESC").fetchall()]
    conn.close()
    return jsonify({"alerts": alerts, "long_term": long_term})


@app.route("/api/departments", methods=["GET"])
def api_get_departments():
    conn = get_db()
    depts = get_departments_list(conn)
    conn.close()
    return jsonify({"departments": depts, "names": [d["name"] for d in depts]})


@app.route("/api/admin/departments", methods=["POST"])
@roles_required("admin")
def api_create_department():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    code = (data.get("code") or "").strip().upper()
    zonal_office = (data.get("zonal_office") or "").strip() or f"{name} Directorate"
    officer = (data.get("officer") or "").strip() or "Nodal Officer (Unassigned)"
    email = (data.get("email") or "").strip().lower()
    try:
        base_sla_hours = max(6, min(240, int(data.get("base_sla_hours") or 48)))
    except Exception:
        base_sla_hours = 48

    if not name or len(name) < 3:
        return jsonify({"error": "Department name (at least 3 characters) is required."}), 400
    if not code:
        code = "".join(w[0] for w in name.split() if w[0].isalpha())[:4].upper() or "DEP"
    if not email:
        email = f"{code.lower()}@gov.in"

    conn = get_db()
    if conn.execute("SELECT id FROM departments WHERE lower(name) = ?", (name.lower(),)).fetchone():
        conn.close()
        return jsonify({"error": f"Department '{name}' already exists."}), 409

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.execute(
        "INSERT INTO departments (name, code, zonal_office, officer, email, base_sla_hours, created_at) VALUES (?,?,?,?,?,?,?)",
        (name, code, zonal_office, officer, email, base_sla_hours, now_str),
    )
    conn.commit()
    dept_id = cur.lastrowid
    conn.close()
    return jsonify({"message": f"Department '{name}' ({code}) created successfully!", "id": dept_id}), 201


@app.route("/api/admin/departments/<int:dept_id>", methods=["PATCH", "POST"])
@roles_required("admin")
def api_update_department(dept_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    row = conn.execute("SELECT * FROM departments WHERE id = ?", (dept_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Department not found."}), 404

    zonal_office = (data.get("zonal_office") or row["zonal_office"]).strip()
    officer = (data.get("officer") or row["officer"]).strip()
    email = (data.get("email") or row["email"]).strip().lower()
    try:
        base_sla_hours = max(6, min(240, int(data.get("base_sla_hours") or row["base_sla_hours"])))
    except Exception:
        base_sla_hours = row["base_sla_hours"]

    conn.execute(
        "UPDATE departments SET zonal_office=?, officer=?, email=?, base_sla_hours=? WHERE id=?",
        (zonal_office, officer, email, base_sla_hours, dept_id),
    )
    conn.commit()
    conn.close()
    return jsonify({"message": f"Updated department '{row['name']}'."})


@app.route("/api/admin/departments/<int:dept_id>", methods=["DELETE"])
@roles_required("admin")
def api_delete_department(dept_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM departments WHERE id = ?", (dept_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Department not found."}), 404

    active_tickets = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE department = ? AND status NOT IN ('Resolved', 'Closed', 'Rejected (Fake)', 'Merged Duplicate')",
        (row["name"],),
    ).fetchone()[0]
    if active_tickets > 0:
        conn.close()
        return jsonify({"error": f"Cannot delete '{row['name']}' while {active_tickets} open ticket(s) are assigned to it. Reassign them first."}), 409

    conn.execute("DELETE FROM departments WHERE id = ?", (dept_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Department '{row['name']}' removed."})


@app.route("/api/admin/officers", methods=["GET"])
@roles_required("admin")
def api_list_officers():
    conn = get_db()
    st = request.args.get("state_ut", "").strip()
    dist = request.args.get("district", "").strip()
    dept = request.args.get("department", "").strip()
    role_f = request.args.get("role", "").strip()
    q = request.args.get("q", "").strip()
    try:
        limit = max(10, min(500, int(request.args.get("limit", 60))))
    except Exception:
        limit = 60

    total_all = conn.execute("SELECT COUNT(*) FROM users WHERE role IN ('officer', 'state_admin', 'admin')").fetchone()[0]

    where = "WHERE role IN ('officer', 'state_admin', 'admin')"
    params = []
    if st:
        where += " AND state_ut = ?"
        params.append(st)
    if dist:
        where += " AND district = ?"
        params.append(dist)
    if dept:
        where += " AND department = ?"
        params.append(dept)
    if role_f in ("officer", "state_admin", "admin"):
        where += " AND role = ?"
        params.append(role_f)
    if q:
        where += " AND (full_name LIKE ? OR email LIKE ? OR district LIKE ? OR state_ut LIKE ?)"
        params.extend([f"%{q}%"] * 4)

    matched_count = conn.execute(f"SELECT COUNT(*) FROM users {where}", params).fetchone()[0]
    officers = [
        dict(u)
        for u in conn.execute(
            f"SELECT id, full_name, email, phone, role, department, state_ut, district, is_active, created_at FROM users {where} ORDER BY CASE role WHEN 'admin' THEN 1 WHEN 'state_admin' THEN 2 ELSE 3 END, state_ut, district, department LIMIT ?",
            params + [limit],
        ).fetchall()
    ]
    depts = get_departments_list(conn)
    conn.close()
    return jsonify({
        "officers": officers,
        "matched_count": matched_count,
        "total_count": total_all,
        "departments": [d["name"] for d in depts],
        "department_details": depts,
    })


@app.route("/api/admin/officers/<int:user_id>", methods=["PATCH", "POST"])
@roles_required("admin")
def api_update_officer(user_id):
    current = get_current_user()
    data = request.get_json(silent=True) or {}
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "User account not found."}), 404

    full_name = (data.get("full_name") or row["full_name"]).strip()
    role = (data.get("role") or row["role"]).strip().lower()
    if role not in ("officer", "state_admin", "admin"):
        role = row["role"]

    live_depts = get_all_departments(conn)
    department = data.get("department", row["department"])
    state_ut = (data.get("state_ut", row["state_ut"]) or "").strip() or None
    district = (data.get("district", row["district"]) or "").strip() or None

    if role == "admin":
        department, state_ut, district = None, None, None
    elif role == "state_admin":
        department, district = None, None
    elif department not in live_depts:
        conn.close()
        return jsonify({"error": f"Invalid department '{department}'."}), 400

    is_active = row["is_active"]
    if "is_active" in data:
        if user_id == current["id"] and not bool(data["is_active"]):
            conn.close()
            return jsonify({"error": "You cannot suspend your own active admin account."}), 400
        is_active = 1 if data["is_active"] else 0

    new_password = (data.get("password") or "").strip()
    if new_password:
        if len(new_password) < 6:
            conn.close()
            return jsonify({"error": "New password must be at least 6 characters."}), 400
        pw_hash = generate_password_hash(new_password)
        conn.execute(
            "UPDATE users SET full_name=?, role=?, department=?, state_ut=?, district=?, is_active=?, password_hash=? WHERE id=?",
            (full_name, role, department, state_ut, district, is_active, pw_hash, user_id),
        )
    else:
        conn.execute(
            "UPDATE users SET full_name=?, role=?, department=?, state_ut=?, district=?, is_active=? WHERE id=?",
            (full_name, role, department, state_ut, district, is_active, user_id),
        )
    conn.commit()
    conn.close()
    return jsonify({"message": f"Updated account for {full_name} successfully."})


@app.route("/api/admin/officers/<int:user_id>", methods=["DELETE"])
@roles_required("admin")
def api_delete_officer(user_id):
    current = get_current_user()
    if user_id == current["id"]:
        return jsonify({"error": "You cannot delete your own active admin account."}), 400
    conn = get_db()
    row = conn.execute("SELECT full_name FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Officer account not found."}), 404
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Removed account '{row['full_name']}'."})





@app.route("/api/public/state-admins", methods=["GET"])
def api_public_state_admins():
    conn = get_db()
    rows = [
        dict(r)
        for r in conn.execute(
            "SELECT full_name, email, state_ut FROM users WHERE role = 'state_admin' AND is_active = 1 ORDER BY state_ut ASC"
        ).fetchall()
    ]
    conn.close()
    for r in rows:
        meta = INDIA_REGIONS.get(r["state_ut"], {})
        r["region_type"] = meta.get("type", "State")
        r["code"] = meta.get("code", "")
    return jsonify({"state_admins": rows, "count": len(rows)})


@app.route("/api/india-hierarchy", methods=["GET"])
def api_india_hierarchy():
    return jsonify(get_hierarchy_summary())


@app.route("/api/governance/regional", methods=["GET"])
def api_regional_governance():
    conn = get_db()
    reg = compute_regional_governance(conn)
    conn.close()
    return jsonify(reg)




# ==================== CONTACT US & VIGILANCE / ANTI-CORRUPTION API ====================

@app.route("/api/vigilance", methods=["POST"])
def api_create_vigilance_ticket():
    """Allow citizens or users to directly report system flaws, corruption, or contact State/National Admins."""
    data = request.get_json(silent=True) or {}
    user = get_current_user()

    is_anonymous = 1 if data.get("is_anonymous") else 0
    reporter_name = "Anonymous Whistleblower" if is_anonymous else (data.get("reporter_name") or (user["full_name"] if user else "")).strip()
    reporter_email = (data.get("reporter_email") or (user["email"] if user else "")).strip().lower()
    reporter_phone = (data.get("reporter_phone") or (user.get("phone") if user else "") or "").strip()
    category = (data.get("category") or "System Flaw / Bug").strip()
    target_level = (data.get("target_level") or "national_admin").strip().lower()
    if target_level not in ("state_admin", "national_admin"):
        target_level = "national_admin"

    state_ut = (data.get("state_ut") or "").strip() or None
    district = (data.get("district") or "").strip() or None
    if target_level == "state_admin" and (not state_ut or state_ut not in INDIA_REGIONS):
        return jsonify({"error": "Please select a valid State or Union Territory when routing to a State/UT Admin."}), 400

    related_ticket_id = (data.get("related_ticket_id") or "").strip().upper() or None
    subject = (data.get("subject") or "").strip()
    details = (data.get("details") or "").strip()

    if not is_anonymous and len(reporter_name) < 2:
        return jsonify({"error": "Please enter your name (or check 'Submit Anonymously')."}), 400
    if not reporter_email or "@" not in reporter_email:
        return jsonify({"error": "Please provide a valid contact email so we can send you updates."}), 400
    if len(subject) < 5 or len(details) < 15:
        return jsonify({"error": "Please provide a clear subject (min 5 chars) and detailed description (min 15 chars)."}), 400

    conn = get_db()
    cnt = conn.execute("SELECT COUNT(*) FROM vigilance_tickets").fetchone()[0] + 101
    vig_id = f"VIG-{datetime.now().year}-{cnt}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn.execute(
        """
        INSERT INTO vigilance_tickets (
            vigilance_id, reporter_name, reporter_email, reporter_phone, category,
            target_level, state_ut, district, related_ticket_id, subject, details,
            is_anonymous, status, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'Open',?,?)
        """,
        (vig_id, reporter_name, reporter_email, reporter_phone, category,
         target_level, state_ut, district, related_ticket_id, subject, details,
         is_anonymous, now_str, now_str),
    )
    create_notification(
        conn,
        f"Vigilance / System Alert ({vig_id})",
        f"{category}: {subject}",
        notif_type="alert",
        ticket_id=vig_id,
        target_role="state_admin" if target_level == "state_admin" else "admin",
        target_state_ut=state_ut if target_level == "state_admin" else None,
    )
    conn.commit()
    conn.close()

    routed_to = f"State/UT Nodal Admin ({state_ut})" if target_level == "state_admin" else "National Chief Administrator (New Delhi)"
    return jsonify({
        "message": f"Vigilance & Support Ticket {vig_id} submitted directly to {routed_to}.",
        "vigilance_id": vig_id,
        "routed_to": routed_to,
    }), 201


@app.route("/api/vigilance", methods=["GET"])
@roles_required("state_admin", "admin")
def api_list_vigilance_tickets():
    """State/UT Admins see tickets routed to their State/UT; National Admin sees all."""
    user = get_current_user()
    conn = get_db()
    if user["role"] == "state_admin" and user.get("state_ut"):
        rows = conn.execute(
            "SELECT * FROM vigilance_tickets WHERE target_level = 'state_admin' AND state_ut = ? ORDER BY created_at DESC",
            (user["state_ut"],),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM vigilance_tickets ORDER BY created_at DESC").fetchall()
    conn.close()
    return jsonify({"tickets": [dict(r) for r in rows], "count": len(rows)})


@app.route("/api/vigilance/<vigilance_id>", methods=["PATCH", "POST"])
@roles_required("state_admin", "admin")
def api_update_vigilance_ticket(vigilance_id):
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "Under Investigation").strip()
    response_note = (data.get("admin_response") or "").strip()
    if status not in ("Open", "Under Investigation", "Action Taken", "Resolved"):
        return jsonify({"error": "Invalid vigilance status."}), 400

    conn = get_db()
    row = conn.execute("SELECT * FROM vigilance_tickets WHERE vigilance_id = ?", (vigilance_id.upper(),)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Vigilance ticket not found."}), 404
    if user["role"] == "state_admin" and row["state_ut"] != user.get("state_ut"):
        conn.close()
        return jsonify({"error": "Forbidden: You can only update vigilance tickets for your State/UT."}), 403

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "UPDATE vigilance_tickets SET status=?, admin_response=?, updated_at=? WHERE vigilance_id=?",
        (status, response_note or row["admin_response"], now_str, vigilance_id.upper()),
    )
    conn.commit()
    conn.close()
    return jsonify({"message": f"Vigilance ticket {vigilance_id.upper()} updated to {status}."})




# ==================== NOTIFICATIONS & QUERY MESSAGE BOX API ====================

@app.route("/api/notifications", methods=["GET"])
@login_required
def api_get_notifications():
    user = get_current_user()
    conn = get_db()
    items = get_user_notifications(conn, user, limit=30)
    conn.close()
    unread = sum(1 for n in items if not n["is_read"])
    return jsonify({"notifications": items, "unread_count": unread})


@app.route("/api/notifications/<int:notif_id>/read", methods=["POST"])
@login_required
def api_mark_notification_read(notif_id):
    conn = get_db()
    conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", (notif_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Notification marked as read."})


@app.route("/api/notifications/read-all", methods=["POST"])
@login_required
def api_mark_all_notifications_read():
    user = get_current_user()
    conn = get_db()
    items = get_user_notifications(conn, user, limit=200)
    ids = [n["id"] for n in items if not n["is_read"]]
    if ids:
        placeholders = ",".join("?" for _ in ids)
        conn.execute(f"UPDATE notifications SET is_read = 1 WHERE id IN ({placeholders})", ids)
        conn.commit()
    conn.close()
    return jsonify({"message": f"Marked {len(ids)} notification(s) as read."})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
