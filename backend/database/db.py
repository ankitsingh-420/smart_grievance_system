import json
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from config import DATABASE_PATH, DEPARTMENTS


def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('citizen', 'officer', 'state_admin', 'admin')),
        department TEXT,
        state_ut TEXT,
        district TEXT,
        is_active INTEGER DEFAULT 1,
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS departments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        code TEXT NOT NULL,
        zonal_office TEXT NOT NULL,
        officer TEXT NOT NULL,
        email TEXT NOT NULL,
        base_sla_hours INTEGER DEFAULT 48,
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_id TEXT UNIQUE NOT NULL,
        user_id INTEGER,
        citizen_name TEXT NOT NULL,
        citizen_contact TEXT NOT NULL,
        channel TEXT DEFAULT 'Citizen Portal',
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        ai_summary TEXT,
        state_ut TEXT DEFAULT 'Punjab',
        region_type TEXT DEFAULT 'State',
        district TEXT DEFAULT 'Amritsar',
        location_text TEXT NOT NULL,
        latitude REAL,
        longitude REAL,
        image_filename TEXT,
        image_hash TEXT,
        after_image_filename TEXT,
        department TEXT NOT NULL,
        subcategory TEXT,
        zonal_office TEXT,
        assigned_officer TEXT,
        ai_confidence REAL DEFAULT 0.0,
        matched_keywords TEXT,
        extracted_entities TEXT,
        priority TEXT DEFAULT 'Medium',
        priority_score INTEGER DEFAULT 40,
        sentiment_score REAL DEFAULT 0.0,
        sentiment_label TEXT,
        is_duplicate INTEGER DEFAULT 0,
        duplicate_score REAL DEFAULT 0.0,
        duplicate_of TEXT,
        authenticity_score INTEGER DEFAULT 100,
        fake_risk_level TEXT DEFAULT 'Low',
        forensic_flags TEXT,
        image_forensics TEXT,
        status TEXT DEFAULT 'Submitted',
        sla_hours INTEGER DEFAULT 72,
        sla_deadline TEXT,
        is_escalated INTEGER DEFAULT 0,
        resolution_notes TEXT,
        qa_score INTEGER,
        qa_status TEXT,
        qa_notes TEXT,
        reopen_count INTEGER DEFAULT 0,
        is_long_term INTEGER DEFAULT 0,
        project_progress INTEGER DEFAULT 0,
        project_milestone TEXT,
        citizen_rating INTEGER,
        citizen_feedback TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS ticket_timeline (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_id TEXT NOT NULL,
        event_type TEXT NOT NULL,
        actor TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS social_alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_platform TEXT NOT NULL,
        author_handle TEXT NOT NULL,
        content TEXT NOT NULL,
        detected_location TEXT,
        detected_department TEXT,
        sentiment_label TEXT,
        urgency TEXT DEFAULT 'High',
        converted_ticket_id TEXT,
        created_at TEXT NOT NULL
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS vigilance_tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vigilance_id TEXT UNIQUE NOT NULL,
        reporter_name TEXT NOT NULL,
        reporter_email TEXT NOT NULL,
        reporter_phone TEXT,
        category TEXT NOT NULL,
        target_level TEXT NOT NULL CHECK(target_level IN ('state_admin', 'national_admin')),
        state_ut TEXT,
        district TEXT,
        related_ticket_id TEXT,
        subject TEXT NOT NULL,
        details TEXT NOT NULL,
        is_anonymous INTEGER DEFAULT 0,
        status TEXT DEFAULT 'Open',
        admin_response TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        target_role TEXT,
        target_state_ut TEXT,
        target_district TEXT,
        target_department TEXT,
        ticket_id TEXT,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        notif_type TEXT DEFAULT 'info',
        is_read INTEGER DEFAULT 0,
        created_at TEXT NOT NULL
    )
    """)
    conn.commit()

    if conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0] == 0:
        _seed_departments(conn)

    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        _seed_users(conn)

    if conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0] == 0:
        _seed_demo_data(conn)

    if conn.execute("SELECT COUNT(*) FROM social_alerts").fetchone()[0] == 0:
        _seed_social_alerts(conn)

    if conn.execute("SELECT COUNT(*) FROM notifications").fetchone()[0] == 0:
        _seed_notifications(conn)

    conn.close()


def add_timeline_event(conn, ticket_id: str, event_type: str, actor: str, message: str, ts: str = None):
    ts = ts or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO ticket_timeline (ticket_id, event_type, actor, message, created_at) VALUES (?, ?, ?, ?, ?)",
        (ticket_id, event_type, actor, message, ts),
    )


def generate_ticket_id(conn) -> str:
    count = conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0] + 1001
    return f"GRV-{datetime.now().year}-{count}"


def check_and_escalate_slas(conn):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rows = conn.execute(
        """
        SELECT ticket_id, zonal_office FROM complaints
        WHERE status NOT IN ('Resolved', 'Closed', 'Rejected (Fake)', 'Merged Duplicate')
          AND is_escalated = 0 AND sla_deadline IS NOT NULL AND sla_deadline < ?
        """,
        (now_str,),
    ).fetchall()
    for r in rows:
        conn.execute(
            "UPDATE complaints SET is_escalated = 1, status = 'Escalated', updated_at = ? WHERE ticket_id = ?",
            (now_str, r["ticket_id"]),
        )
        add_timeline_event(
            conn, r["ticket_id"], "SLA Escalation", "Automated SLA Monitor",
            f"SLA breached without closure. Auto-escalated to Department Head ({r['zonal_office']}).", now_str,
        )
    if rows:
        conn.commit()


def compute_department_governance(conn) -> dict:
    """Compute governance KPIs, QA scores, reopen rates, SLA compliance, and grades per department."""
    check_and_escalate_slas(conn)
    rows = [dict(r) for r in conn.execute("SELECT * FROM complaints").fetchall()]

    leaderboard = []
    live_depts = get_all_departments(conn)
    for dept_name, meta in live_depts.items():
        dept_rows = [
            r for r in rows
            if r["department"] == dept_name and r["status"] not in ("Rejected (Fake)", "Merged Duplicate", "Flagged (Fake Risk)")
        ]
        total = len(dept_rows)
        resolved = sum(1 for r in dept_rows if r["status"] in ("Resolved", "Closed"))
        escalated = sum(1 for r in dept_rows if r["is_escalated"])
        reopened = sum(1 for r in dept_rows if (r.get("reopen_count") or 0) > 0)
        pending = max(0, total - resolved)
        ratings = [r["citizen_rating"] for r in dept_rows if r.get("citizen_rating")]
        qa_scores = [r["qa_score"] for r in dept_rows if r.get("qa_score") is not None]

        res_rate = round((resolved / total) * 100, 1) if total else 100.0
        sla_comp = round(((total - escalated) / total) * 100, 1) if total else 100.0
        reopen_rate = round((reopened / total) * 100, 1) if total else 0.0
        avg_qa = round(sum(qa_scores) / len(qa_scores), 1) if qa_scores else 88.0
        avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else (4.2 if total == 0 else 3.8)

        if total == 0:
            score = 85.0
        else:
            score = round(0.40 * res_rate + 0.30 * sla_comp + 0.15 * avg_qa + 0.15 * ((avg_rating / 5.0) * 100.0), 1)

        if score >= 90:
            grade, status_tag = "A+", "Exemplary"
        elif score >= 78:
            grade, status_tag = "A", "Performing Well"
        elif score >= 62:
            grade, status_tag = "B", "Satisfactory"
        elif score >= 45:
            grade, status_tag = "C", "Needs Attention"
        else:
            grade, status_tag = "D", "Critical Underperformance"

        leaderboard.append({
            "department": dept_name,
            "code": meta["code"],
            "officer": meta["officer"],
            "total": total,
            "resolved": resolved,
            "pending": pending,
            "escalated": escalated,
            "reopen_rate": reopen_rate,
            "avg_qa_score": avg_qa,
            "resolution_rate": res_rate,
            "sla_compliance": sla_comp,
            "avg_rating": avg_rating,
            "governance_score": score,
            "grade": grade,
            "status_tag": status_tag,
        })

    leaderboard.sort(key=lambda x: (x["governance_score"], x["resolved"]), reverse=True)
    for idx, item in enumerate(leaderboard, start=1):
        item["rank"] = idx

    active_depts = [d for d in leaderboard if d["total"] > 0]
    city_index = round(sum(d["governance_score"] for d in active_depts) / len(active_depts), 1) if active_depts else 85.0

    return {
        "city_governance_index": city_index,
        "top_department": active_depts[0] if active_depts else leaderboard[0],
        "bottom_department": active_depts[-1] if active_depts else leaderboard[-1],
        "leaderboard": leaderboard,
    }




def _seed_departments(conn):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for name, meta in DEPARTMENTS.items():
        conn.execute(
            "INSERT OR IGNORE INTO departments (name, code, zonal_office, officer, email, base_sla_hours, created_at) VALUES (?,?,?,?,?,?,?)",
            (name, meta["code"], meta["zonal_office"], meta["officer"], meta["email"], meta["base_sla_hours"], now_str),
        )
    conn.commit()


def get_departments_list(conn) -> list:
    rows = conn.execute("SELECT * FROM departments ORDER BY id ASC").fetchall()
    return [dict(r) for r in rows]


def get_all_departments(conn) -> dict:
    rows = get_departments_list(conn)
    if not rows:
        return dict(DEPARTMENTS)
    return {
        r["name"]: {
            "id": r["id"],
            "code": r["code"],
            "zonal_office": r["zonal_office"],
            "officer": r["officer"],
            "email": r["email"],
            "base_sla_hours": r["base_sla_hours"],
        }
        for r in rows
    }




def resolve_district_officer(conn, department: str, state_ut: str, district: str) -> tuple:
    """Look up the actual District Officer assigned to (department, state_ut, district).
    Returns (officer_display_name, zonal_office_label). Never leaks another district's officer."""
    row = conn.execute(
        """
        SELECT full_name, email FROM users
        WHERE role = 'officer' AND is_active = 1
          AND department = ? AND state_ut = ? AND district = ?
        ORDER BY id ASC LIMIT 1
        """,
        (department, state_ut, district),
    ).fetchone()
    depts = get_all_departments(conn)
    zonal_base = depts.get(department, {}).get("zonal_office", department)
    zonal_label = f"{zonal_base} — {district}, {state_ut}"
    if row:
        return f"{row['full_name']} ({district}, {state_ut})", zonal_label
    return f"District Nodal Officer — {department} ({district}, {state_ut})", zonal_label


def _region_admin_slug(region_name: str, code: str) -> str:
    special = {
        "Delhi (NCT)": "delhi",
        "Andaman and Nicobar Islands": "andaman",
        "Dadra and Nagar Haveli and Daman and Diu": "dnhdd",
        "Jammu and Kashmir": "jk",
    }
    if region_name in special:
        return special[region_name]
    return "".join(ch for ch in region_name.lower() if ch.isalnum())


def _seed_users(conn):
    from india_hierarchy import INDIA_REGIONS
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    citizen_pw = generate_password_hash("citizen123")
    officer_pw = generate_password_hash("officer123")
    state_pw = generate_password_hash("state123")
    admin_pw = generate_password_hash("admin123")

    users = [
        # Citizens
        ("Sunita Devi", "sunita@citizen.in", "+91-9876543210", citizen_pw, "citizen", None, "Punjab", "Amritsar"),
        ("Priya Mehta", "priya@citizen.in", "+91-9876501122", citizen_pw, "citizen", None, "Delhi (NCT)", "New Delhi"),

        # District Department Officers (distinct per district)
        ("Er. Rajesh Sharma", "rajesh.drainage@gov.in", "+91-183-220101", officer_pw, "officer", "Municipal Engineering & Drainage", "Punjab", "Amritsar"),
        ("Er. Sukhwinder Kaur", "sukhwinder.drainage@gov.in", "+91-161-220101", officer_pw, "officer", "Municipal Engineering & Drainage", "Punjab", "Ludhiana"),
        ("Er. Harpreet Singh", "harpreet.power@gov.in", "+91-161-220102", officer_pw, "officer", "Electricity & Street Lighting", "Punjab", "Ludhiana"),
        ("Er. Kavita Verma", "kavita.pwd@gov.in", "+91-11-2339103", officer_pw, "officer", "Roads & Public Works (PWD)", "Delhi (NCT)", "New Delhi"),
        ("Sh. Manish Gupta", "manish.water@gov.in", "+91-22-2262104", officer_pw, "officer", "Water Supply & Sanitation", "Maharashtra", "Mumbai City"),
        ("Dr. Ananya Nair", "ananya.health@gov.in", "+91-183-220105", officer_pw, "officer", "Public Health & Safety", "Punjab", "Amritsar"),
        ("Smt. Meera Deshmukh", "meera.welfare@gov.in", "+91-522-223106", officer_pw, "officer", "Social Welfare & Pensions", "Uttar Pradesh", "Lucknow"),
        ("Sh. Amanpreet Gill (IPS)", "amanpreet.law@gov.in", "+91-161-240100", officer_pw, "officer", "Law & Order", "Punjab", "Ludhiana"),
        ("Insp. Vikramjit Singh", "vikram.law@gov.in", "+91-183-240100", officer_pw, "officer", "Law & Order", "Punjab", "Amritsar"),

        # National Chief Admin
        ("National Commissioner Vikramjit Gill", "admin@gov.in", "+91-11-23010001", admin_pw, "admin", None, None, None),
    ]

    # Seed ALL 36 State & Union Territory Nodal Admins (28 States + 8 UTs)
    for idx, (region_name, meta) in enumerate(INDIA_REGIONS.items(), start=1):
        slug = _region_admin_slug(region_name, meta["code"])
        email = f"{slug}.admin@gov.in"
        prefix = "UT Nodal Officer" if meta["type"] == "Union Territory" else "State Nodal Officer"
        full_name = f"{prefix} ({region_name})"
        phone = f"+91-11-2400{idx:04d}"
        users.append((full_name, email, phone, state_pw, "state_admin", None, region_name, None))

    # Track already-seeded (department, state_ut, district) slots and emails
    covered_slots = set()
    used_emails = set()
    for u in users:
        used_emails.add(u[1].lower())
        if u[4] == "officer":
            covered_slots.add((u[5], u[6], u[7]))

    # Deterministically generate realistic named officers for EVERY (State/UT, District, Department)
    import random
    rng = random.Random(2026)
    first_names = [
        "Aarav", "Aditya", "Akash", "Alok", "Amit", "Ananya", "Anil", "Anjali", "Ankur", "Arjun",
        "Arvind", "Ashish", "Ashok", "Bhavna", "Deepak", "Devendra", "Divya", "Gaurav", "Geeta", "Gopal",
        "Harish", "Hemant", "Indira", "Jagdish", "Jatin", "Jyoti", "Kailash", "Kamal", "Kavita", "Kiran",
        "Kishore", "Komal", "Lakshmi", "Lalit", "Madhav", "Mahesh", "Mamta", "Manish", "Manoj", "Meena",
        "Mohan", "Mukesh", "Nandini", "Naresh", "Neeraj", "Neha", "Nikhil", "Nisha", "Nitin", "Pankaj",
        "Pooja", "Pradeep", "Prakash", "Pranav", "Prashant", "Praveen", "Preeti", "Priyanka", "Punit", "Rahul",
        "Rajeev", "Rajendra", "Rakesh", "Ramesh", "Rashmi", "Ravi", "Rekha", "Ritu", "Rohit", "Sachin",
        "Sandeep", "Sanjay", "Santosh", "Sarita", "Satish", "Seema", "Shankar", "Shashi", "Sheetal", "Shivam",
        "Shreya", "Shubham", "Siddharth", "Smita", "Sneha", "Sonal", "Subhash", "Sudhir", "Suman", "Sunil",
        "Suresh", "Swati", "Tarun", "Umesh", "Vandana", "Varun", "Vikas", "Vikram", "Vinay", "Vinod",
        "Vishal", "Vivek", "Yogesh", "Zoya",
    ]
    last_names = [
        "Sharma", "Verma", "Gupta", "Singh", "Kumar", "Patel", "Reddy", "Nair", "Iyer", "Rao",
        "Joshi", "Kulkarni", "Deshmukh", "Patil", "Chavan", "Jadhav", "Mehta", "Shah", "Desai", "Bhatt",
        "Chauhan", "Thakur", "Yadav", "Mishra", "Tiwari", "Pandey", "Dubey", "Shukla", "Srivastava", "Tripathi",
        "Banerjee", "Chatterjee", "Mukherjee", "Das", "Sen", "Bose", "Ghosh", "Roy", "Dutta", "Sarkar",
        "Kaur", "Gill", "Sandhu", "Dhillon", "Bajaj", "Kapoor", "Malhotra", "Khanna", "Chopra", "Bhatia",
        "Menon", "Pillai", "Kurian", "Varma", "Naidu", "Murthy", "Subramanian", "Krishnan", "Venkatesh", "Gowda",
        "Hegde", "Shetty", "Kamat", "Pradhan", "Mohanty", "Patnaik", "Behera", "Swain", "Bora", "Kalita",
        "Gogoi", "Hazarika", "Deka", "Sarma", "Choudhury", "Agarwal", "Bansal", "Garg", "Jain", "Singhal",
        "Rathore", "Shekhawat", "Sisodia", "Solanki", "Parmar", "Chaudhary", "Malik", "Hooda", "Dahiya", "Saini",
    ]
    dept_prefixes = {
        "Municipal Engineering & Drainage": "Er.",
        "Roads & Public Works (PWD)": "Er.",
        "Electricity & Street Lighting": "Er.",
        "Water Supply & Sanitation": "Sh.",
        "Public Health & Safety": "Dr.",
        "Social Welfare & Pensions": "Smt.",
        "Law & Order": "Insp.",
        "General Administration": "Sh.",
    }

    phone_seq = 100001
    for region_name, meta in INDIA_REGIONS.items():
        st_code = meta["code"].lower()
        for dist_name in meta["districts"]:
            dist_slug = "".join(ch for ch in dist_name.lower() if ch.isalnum())[:16]
            for dept_name, dmeta in DEPARTMENTS.items():
                if (dept_name, region_name, dist_name) in covered_slots:
                    continue
                d_code = dmeta["code"].lower()
                email = f"{d_code}.{dist_slug}.{st_code}@gov.in"
                if email in used_emails:
                    email = f"{d_code}.{dist_slug}{phone_seq % 97}.{st_code}@gov.in"
                used_emails.add(email)
                prefix = dept_prefixes.get(dept_name, "Sh.")
                full_name = f"{prefix} {rng.choice(first_names)} {rng.choice(last_names)}"
                phone = f"+91-90{phone_seq:08d}"
                phone_seq += 1
                users.append((full_name, email, phone, officer_pw, "officer", dept_name, region_name, dist_name))

    conn.executemany(
        "INSERT INTO users (full_name, email, phone, password_hash, role, department, state_ut, district, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        [(*u, now_str) for u in users],
    )
    conn.commit()


def _seed_social_alerts(conn):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    alerts = [
        ("X / Twitter", "@AmritsarCitizenWatch", "Heavy garbage overflow and unbearable stench outside Bus Stand Crossing for 4 days! #SmartCity #SwachhBharat", "Bus Stand Crossing", "Water Supply & Sanitation", "Distressed / Urgent", "High"),
        ("Digital Newspaper", "Punjab Civic Herald", "Ward 9 Industrial Area stormwater culvert damaged after night rain; commuters facing knee-deep waterlogging.", "Ward 9 Industrial Area", "Municipal Engineering & Drainage", "High Distress / Public Safety Alert", "Critical"),
        ("WhatsApp Bot", "+91-98150-XXXXX", "Model Town Block B streetlights off for a week, very dark for senior citizens walking in evening.", "Model Town Block B", "Electricity & Street Lighting", "Distressed / Urgent", "High"),
        ("Community Forum", "RanjitAvenueRWAGroup", "Main drinking water pipeline leaking near Sector 2 market since morning, wasting thousands of liters.", "Ranjit Avenue Sector 2", "Water Supply & Sanitation", "Dissatisfied / Negative", "Medium"),
    ]
    for a in alerts:
        conn.execute(
            "INSERT INTO social_alerts (source_platform, author_handle, content, detected_location, detected_department, sentiment_label, urgency, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (*a, now_str),
        )
    conn.commit()


def _seed_demo_data(conn):
    now = datetime.now()
    sunita_id = conn.execute("SELECT id FROM users WHERE email = 'sunita@citizen.in'").fetchone()["id"]
    priya_id = conn.execute("SELECT id FROM users WHERE email = 'priya@citizen.in'").fetchone()["id"]

    samples = [
        ("GRV-2026-1001", sunita_id, "Sunita Devi", "sunita@citizen.in", "Citizen Portal",
         "Blocked drainage near Ward 12 Primary School",
         "The drainage near Ward 12 Primary School has been blocked for three weeks. Water is collecting on the road and children cannot reach school safely.",
         "Blocked drainage outside Ward 12 Primary School causing road waterlogging & child safety risk.",
         "Ward 12 Primary School Road, Amritsar", 31.6340, 74.8723,
         "Municipal Engineering & Drainage", "Drainage & Stormwater Management", "Municipal Engineering Division (Ward 12)",
         "Er. Rajesh Sharma (Zonal Engineer)", 0.96, ["drainage", "blocked", "water collecting"],
         {"ward": "Ward 12", "duration": "for three weeks", "landmarks": ["Primary School", "School"]},
         "Critical", 88, -0.78, "High Distress / Public Safety Alert", 0, 0.0, None, 96, "Low", [],
         "Field Inspection", 48, 34, 0, "Field inspection team dispatched with suction tanker.", None, None, None, 0, 1, 65, "Desilting & Culvert Reconstruction (Phase 2 of 3)", None, None),

        ("GRV-2026-1002", sunita_id, "Ramesh Kumar", "ramesh.k@example.com", "WhatsApp",
         "Waterlogging and blocked drain outside Ward 12 school",
         "Drainage outside Ward 12 Primary School is completely choked for weeks. Dirty water is stagnant on the road making it unsafe for school children.",
         "Duplicate report of Ward 12 Primary School drainage waterlogging.",
         "Outside Ward 12 Primary School", 31.6343, 74.8726,
         "Municipal Engineering & Drainage", "Drainage & Stormwater Management", "Municipal Engineering Division (Ward 12)",
         "Er. Rajesh Sharma (Zonal Engineer)", 0.94, ["drainage", "blocked", "waterlogging", "stagnant"],
         {"ward": "Ward 12", "duration": "for weeks", "landmarks": ["Primary School", "School"]},
         "High", 76, -0.68, "Distressed / Urgent", 1, 86.4, "GRV-2026-1001", 92, "Low", [],
         "Merged Duplicate", 48, 10, 0, "Auto-linked & merged with active parent ticket GRV-2026-1001.", None, None, None, 0, 0, 0, None, None, None),

        ("GRV-2026-1003", sunita_id, "Gurpreet Singh", "gurpreet.s@example.com", "24x7 Call Center",
         "Dangling live electric wire & broken streetlight at Sector 4",
         "A live electric wire is hanging dangerously low near Sector 4 Market bus stand and streetlights have been dead for 5 days. Risk of electric shock!",
         "Critical electrocution hazard from dangling live wire & dead streetlights at Sector 4.",
         "Sector 4 Market Bus Stand", 31.6415, 74.8650,
         "Electricity & Street Lighting", "Power Distribution & Street Illumination", "Electrical & Power Distribution Wing (Sector 4)",
         "Er. Harpreet Singh (Assistant Engineer)", 0.97, ["dangling wire", "electric", "streetlight"],
         {"ward": "Sector 4", "duration": "for 5 days", "landmarks": ["Market", "Bus Stand"]},
         "Critical", 94, -0.85, "High Distress / Public Safety Alert", 0, 11.2, None, 95, "Low", [],
         "Escalated", 12, 28, 1, "Escalated to Chief Electrical Engineer due to SLA breach.", None, None, None, 0, 0, 0, None, None, None),

        ("GRV-2026-1004", None, "Anon User", "spam999@fake.xyz", "Social Media",
         "asdfghjkl test fake complaint click here",
         "aaaaaa testing dummy complaint buy now http://promo-link.example lololol",
         "Quarantined spam/bot submission.",
         "Unknown location", 31.6100, 74.8900,
         "General Administration", "General Civic Redressal", "Central Grievance Cell (Central Zone)",
         "Sh. Vikramjit Gill (Nodal Officer)", 0.55, [],
         {"ward": "Central Zone", "duration": None, "landmarks": []},
         "Low", 20, 0.0, "Neutral / Routine", 0, 0.0, None, 18, "High",
         ["Scikit-learn Fake/Spam ML Classifier flagged submission (98% fake probability)", "Repeated character spam pattern detected"],
         "Flagged (Fake Risk)", 120, 6, 0, "Quarantined automatically by AI Fake Complaint Detector.", None, None, None, 0, 0, 0, None, None, None),

        ("GRV-2026-1005", priya_id, "Priya Mehta", "priya@citizen.in", "Mobile Application",
         "Severe potholes on GT Road near Hall Gate",
         "Large deep potholes on the main road near Hall Gate chowk are causing daily traffic jams and two-wheeler accidents.",
         "Deep road potholes at Hall Gate Chowk causing accidents & congestion.",
         "Hall Gate Chowk, GT Road", 31.6275, 74.8768,
         "Roads & Public Works (PWD)", "Road Repair & Traffic Infrastructure", "Public Works & Highways Division (Central Zone)",
         "Er. Kavita Verma (Executive Engineer)", 0.93, ["potholes", "road"],
         {"ward": "Central Zone", "duration": None, "landmarks": ["Chowk"]},
         "High", 70, -0.52, "Distressed / Urgent", 0, 15.0, None, 94, "Low", [],
         "Closed", 48, 65, 0, "Road patched and resurfaced with hot-mix asphalt on schedule.", 94, "Verified Closure", "AI QA verified corrective asphalt resurfacing remarks & citizen confirmation.", 0, 1, 100, "Final Bitumen Laying & QA Sign-Off Complete", 5, "Very fast response and clean repair work!"),

        ("GRV-2026-1006", sunita_id, "Sunita Devi", "sunita@citizen.in", "WhatsApp",
         "Contaminated drinking water supply in Ward 7",
         "Our residential colony in Ward 7 has been receiving muddy, contaminated water for 4 days. Elderly residents and children are falling sick.",
         "Contaminated potable water in Ward 7 causing illness among children & elderly.",
         "Ward 7, Green Avenue Colony", 31.6480, 74.8780,
         "Water Supply & Sanitation", "Potable Water & Solid Waste Management", "Jal Board & Sanitation Directorate (Ward 7)",
         "Sh. Manish Gupta (Sanitation Officer)", 0.95, ["contaminated water", "drinking water"],
         {"ward": "Ward 7", "duration": "for 4 days", "landmarks": ["Colony"]},
         "Critical", 86, -0.74, "High Distress / Public Safety Alert", 0, 19.0, None, 97, "Low", [],
         "Assigned", 12, 9, 0, "Water sampling van scheduled for inspection.", None, None, None, 0, 1, 35, "Pipeline Valve Isolation & Lab Testing (Phase 1 of 3)", None, None),

        ("GRV-2026-1007", priya_id, "Mohan Lal", "mohan.lal@example.com", "Manual Registration",
         "Old age pension delayed for 3 months",
         "My senior citizen old age pension has not been credited since 3 months despite submitting Aadhaar KYC verification at Ward 3 office.",
         "3-month old-age pension disbursement delay after KYC at Ward 3.",
         "Ward 3 Social Welfare Center", 31.6210, 74.8615,
         "Social Welfare & Pensions", "Citizen Entitlements & Benefit Disbursement", "Department of Social Welfare (Ward 3)",
         "Smt. Meera Deshmukh (Welfare Officer)", 0.98, ["pension", "old age", "senior citizen", "aadhaar"],
         {"ward": "Ward 3", "duration": "since 3 months", "landmarks": []},
         "High", 66, -0.48, "Distressed / Urgent", 0, 8.0, None, 98, "Low", [],
         "Resolved", 48, 90, 0, "Bank IFSC mismatch corrected; pending 3 months arrears released via DBT.", 91, "Verified Closure", "DBT release verified against citizen entitlement record.", 0, 0, 100, None, 4, "Received arrears in bank account. Thank you."),

        ("GRV-2026-1008", priya_id, "Dr. Simranjit Kaur", "simran.k@example.com", "Newspaper Report",
         "Mosquito breeding & dengue risk near Ward 12 Canal",
         "Stagnant garbage dump and open drain near Ward 12 hospital has caused severe mosquito breeding and rising dengue cases.",
         "Dengue outbreak & mosquito breeding near Ward 12 Civil Hospital.",
         "Ward 12 Civil Hospital Road", 31.6355, 74.8705,
         "Public Health & Safety", "Civic Health & Vector Control", "Municipal Health & Safety Cell (Ward 12)",
         "Dr. Ananya Nair (Chief Health Officer)", 0.91, ["mosquito", "dengue", "hospital"],
         {"ward": "Ward 12", "duration": None, "landmarks": ["Hospital"]},
         "Critical", 84, -0.70, "High Distress / Public Safety Alert", 0, 28.5, None, 95, "Low", [],
         "Supervisory Verification", 12, 8, 0, "Fogging machine and sanitation drive underway; awaiting supervisory sign-off.", None, None, None, 0, 0, 75, None, None, None),
    ]

    for s in samples:
        (tid, uid, cname, contact, channel, title, desc, ai_sum, loc, lat, lng, dept, subcat, zonal, officer, conf, kws, ents,
         prio, pscore, sscore, slabel, isdup, dscore, dupof, auth, risk, flags, status, sla_h, offset_h,
         isesc, notes, qa_score, qa_status, qa_notes, reopen_cnt, is_lt, prog, milestone, rating, fb) = s
        created_dt = now - timedelta(hours=offset_h)
        sla_dt = created_dt + timedelta(hours=sla_h)
        c_str = created_dt.strftime("%Y-%m-%d %H:%M:%S")
        sla_str = sla_dt.strftime("%Y-%m-%d %H:%M:%S")

        conn.execute(
            """
            INSERT INTO complaints (
                ticket_id, user_id, citizen_name, citizen_contact, channel, title, description, ai_summary, location_text,
                latitude, longitude, image_filename, image_hash, after_image_filename,
                department, subcategory, zonal_office, assigned_officer, ai_confidence,
                matched_keywords, extracted_entities,
                priority, priority_score, sentiment_score, sentiment_label,
                is_duplicate, duplicate_score, duplicate_of,
                authenticity_score, fake_risk_level, forensic_flags, image_forensics,
                status, sla_hours, sla_deadline, is_escalated, resolution_notes,
                qa_score, qa_status, qa_notes, reopen_count, is_long_term, project_progress, project_milestone,
                citizen_rating, citizen_feedback, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (tid, uid, cname, contact, channel, title, desc, ai_sum, loc, lat, lng, None, None, None,
             dept, subcat, zonal, officer, conf, json.dumps(kws), json.dumps(ents),
             prio, pscore, sscore, slabel, isdup, dscore, dupof, auth, risk,
             json.dumps(flags), json.dumps({"status": "Verified / Demo"}),
             status, sla_h, sla_str, isesc, notes, qa_score, qa_status, qa_notes, reopen_cnt, is_lt, prog, milestone,
             rating, fb, c_str, c_str),
        )
        add_timeline_event(conn, tid, f"Submitted ({channel})", cname, f"Grievance registered via {channel}.", c_str)
        add_timeline_event(conn, tid, "AI Analysis & Routing", "AI Governance Engine",
                           f"Classified as {dept} ({int(conf*100)}% conf), Priority: {prio}, Authenticity: {auth}/100. Routed to {officer}.",
                           (created_dt + timedelta(seconds=2)).strftime("%Y-%m-%d %H:%M:%S"))
        if isdup:
            add_timeline_event(conn, tid, "Duplicate Merged", "AI Deduplication Engine",
                               f"Detected {dscore}% similarity with {dupof}. Auto-merged.",
                               (created_dt + timedelta(seconds=5)).strftime("%Y-%m-%d %H:%M:%S"))
        if isesc:
            add_timeline_event(conn, tid, "SLA Escalation", "Automated SLA Monitor",
                               f"SLA ({sla_h}h) breached without closure. Auto-escalated to Zonal Head.",
                               (sla_dt + timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S"))
        if status in ("Resolved", "Closed"):
            add_timeline_event(conn, tid, f"{status} (AI QA: {qa_score}/100)", officer, notes,
                               (created_dt + timedelta(hours=18)).strftime("%Y-%m-%d %H:%M:%S"))
    conn.commit()


    # Assign diverse States, Union Territories & Districts to seeded demo tickets + district-accurate officers
    geo_assignments = [
        ("GRV-2026-1001", "Punjab", "State", "Amritsar"),
        ("GRV-2026-1002", "Punjab", "State", "Amritsar"),
        ("GRV-2026-1003", "Punjab", "State", "Ludhiana"),
        ("GRV-2026-1004", "Uttar Pradesh", "State", "Lucknow"),
        ("GRV-2026-1005", "Delhi (NCT)", "Union Territory", "New Delhi"),
        ("GRV-2026-1006", "Maharashtra", "State", "Mumbai City"),
        ("GRV-2026-1007", "Uttar Pradesh", "State", "Lucknow"),
        ("GRV-2026-1008", "Jammu and Kashmir", "Union Territory", "Srinagar"),
    ]
    for tid, st, rtype, dist in geo_assignments:
        row = conn.execute("SELECT department FROM complaints WHERE ticket_id=?", (tid,)).fetchone()
        if row:
            off_name, zonal_lbl = resolve_district_officer(conn, row["department"], st, dist)
            conn.execute(
                "UPDATE complaints SET state_ut=?, region_type=?, district=?, assigned_officer=?, zonal_office=? WHERE ticket_id=?",
                (st, rtype, dist, off_name, zonal_lbl, tid),
            )

    # Seed GRV-2026-1009 for the new Law & Order department in Ludhiana, Punjab
    c_str = (now - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S")
    sla_str = (now + timedelta(hours=9)).strftime("%Y-%m-%d %H:%M:%S")
    off_law, zonal_law = resolve_district_officer(conn, "Law & Order", "Punjab", "Ludhiana")
    conn.execute(
        """
        INSERT OR IGNORE INTO complaints (
            ticket_id, user_id, citizen_name, citizen_contact, channel, title, description, ai_summary,
            state_ut, region_type, district, location_text, latitude, longitude,
            department, subcategory, zonal_office, assigned_officer, ai_confidence,
            matched_keywords, extracted_entities, priority, priority_score, sentiment_score, sentiment_label,
            is_duplicate, duplicate_score, authenticity_score, fake_risk_level, forensic_flags, image_forensics,
            status, sla_hours, sla_deadline, is_escalated, resolution_notes, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        ("GRV-2026-1009", sunita_id, "Sunita Devi", "sunita@citizen.in", "Citizen Portal",
         "Late-night rash driving & chain snatching near Sarabha Nagar Market",
         "Frequent chain snatching and rash driving incidents near Sarabha Nagar Market in Ludhiana for 5 days. Citizens and students feel unsafe; urgent police patrolling and CCTV needed.",
         "Public safety & patrolling request for Sarabha Nagar Market, Ludhiana.",
         "Punjab", "State", "Ludhiana", "Sarabha Nagar Market, Ludhiana", 30.8920, 75.8180,
         "Law & Order", "Policing, Public Safety & Civic Security", zonal_law, off_law, 0.96,
         json.dumps(["chain snatching", "rash driving", "police patrolling"]),
         json.dumps({"ward": "Sarabha Nagar", "duration": "for 5 days", "landmarks": ["Market"]}),
         "Critical", 89, -0.76, "High Distress / Public Safety Alert",
         0, 0.0, 97, "Low", json.dumps([]), json.dumps({"status": "Verified / Demo"}),
         "Assigned", 12, sla_str, 0, "Beat patrol unit alerted for evening surveillance.", c_str, c_str),
    )
    add_timeline_event(conn, "GRV-2026-1009", "Submitted (Citizen Portal)", "Sunita Devi", "Grievance registered for Ludhiana, Punjab.", c_str)
    add_timeline_event(conn, "GRV-2026-1009", "AI Analysis & Routing", "AI Governance Engine", f"Classified as Law & Order (96% conf) and routed to {off_law}.", c_str)
    conn.commit()




def compute_regional_governance(conn) -> dict:
    """Compute State / UT & District-level grievance load, population density ratio, and resolution performance."""
    from india_hierarchy import INDIA_REGIONS, get_hierarchy_summary
    check_and_escalate_slas(conn)
    rows = [dict(r) for r in conn.execute("SELECT * FROM complaints").fetchall()]
    summary = get_hierarchy_summary()

    region_stats = []
    for r_name, meta in INDIA_REGIONS.items():
        r_rows = [r for r in rows if (r.get("state_ut") or "Punjab") == r_name and r["status"] not in ("Rejected (Fake)", "Merged Duplicate")]
        total = len(r_rows)
        resolved = sum(1 for r in r_rows if r["status"] in ("Resolved", "Closed"))
        escalated = sum(1 for r in r_rows if r["is_escalated"])
        res_rate = round((resolved / total) * 100, 1) if total else 100.0
        # Active districts with tickets
        dist_counts = {}
        for r in r_rows:
            d = r.get("district") or "Other"
            dist_counts[d] = dist_counts.get(d, 0) + 1

        region_stats.append({
            "state_ut": r_name,
            "type": meta["type"],
            "code": meta["code"],
            "capital": meta["capital"],
            "population": meta["population"],
            "population_millions": round(meta["population"] / 1_000_000, 2),
            "total_districts": meta["total_districts"],
            "total_complaints": total,
            "resolved": resolved,
            "escalated": escalated,
            "resolution_rate": res_rate,
            "top_districts": sorted(dist_counts.items(), key=lambda x: x[1], reverse=True)[:5],
        })

    # Sort: regions with active complaints first, then by population descending
    region_stats.sort(key=lambda x: (x["total_complaints"], x["population"]), reverse=True)
    return {
        "total_states": summary["total_states"],
        "total_uts": summary["total_uts"],
        "total_districts_india": summary["total_districts_india"],
        "total_population": summary["total_population"],
        "regions": region_stats,
    }


def create_notification(
    conn,
    title: str,
    message: str,
    notif_type: str = "info",
    ticket_id: str = None,
    user_id: int = None,
    target_role: str = None,
    target_state_ut: str = None,
    target_district: str = None,
    target_department: str = None,
):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """
        INSERT INTO notifications (
            user_id, target_role, target_state_ut, target_district, target_department,
            ticket_id, title, message, notif_type, is_read, created_at
        ) VALUES (?,?,?,?,?,?,?,?,?,0,?)
        """,
        (user_id, target_role, target_state_ut, target_district, target_department,
         ticket_id, title, message, notif_type, now_str),
    )


def get_user_notifications(conn, user: dict, limit: int = 30) -> list:
    """Return notifications directly for user_id OR matching their role/state/district/department scope."""
    role = user.get("role")
    uid = user.get("id")
    st = user.get("state_ut")
    dist = user.get("district")
    dept = user.get("department")

    conditions = ["user_id = ?"]
    params = [uid]

    if role == "admin":
        conditions.append("target_role = 'admin'")
    elif role == "state_admin" and st:
        conditions.append("(target_role = 'state_admin' AND target_state_ut = ?)")
        params.append(st)
    elif role == "officer" and dept and st and dist:
        conditions.append("(target_role = 'officer' AND target_department = ? AND target_state_ut = ? AND target_district = ?)")
        params.extend([dept, st, dist])

    where_sql = " OR ".join(conditions)
    rows = conn.execute(
        f"SELECT * FROM notifications WHERE {where_sql} ORDER BY id DESC LIMIT ?",
        params + [limit],
    ).fetchall()
    return [dict(r) for r in rows]


def _seed_notifications(conn):
    sunita = conn.execute("SELECT id FROM users WHERE email = 'sunita@citizen.in'").fetchone()
    priya = conn.execute("SELECT id FROM users WHERE email = 'priya@citizen.in'").fetchone()

    if sunita:
        create_notification(
            conn,
            "Field Inspection Dispatched (GRV-2026-1001)",
            "Er. Rajesh Sharma dispatched a suction tanker to Ward 12 Primary School, Amritsar.",
            notif_type="info", ticket_id="GRV-2026-1001", user_id=sunita["id"],
        )
        create_notification(
            conn,
            "Law & Order Patrol Alerted (GRV-2026-1009)",
            "Sh. Amanpreet Gill (IPS) acknowledged your Ludhiana safety grievance (12h Critical SLA).",
            notif_type="warning", ticket_id="GRV-2026-1009", user_id=sunita["id"],
        )
    if priya:
        create_notification(
            conn,
            "Grievance Resolved & Verified (GRV-2026-1005)",
            "GT Road potholes near Hall Gate resurfaced (AI QA: 94/100). Thank you for your 5-star rating!",
            notif_type="success", ticket_id="GRV-2026-1005", user_id=priya["id"],
        )

    # Officer, State Admin & National Admin initial notifications
    create_notification(
        conn,
        "Critical Grievance Assigned (GRV-2026-1001)",
        "Blocked drainage near Ward 12 Primary School requires urgent field action.",
        notif_type="alert", ticket_id="GRV-2026-1001",
        target_role="officer", target_department="Municipal Engineering & Drainage",
        target_state_ut="Punjab", target_district="Amritsar",
    )
    create_notification(
        conn,
        "New Law & Order Ticket (GRV-2026-1009)",
        "Late-night rash driving & chain snatching reported at Sarabha Nagar Market, Ludhiana.",
        notif_type="alert", ticket_id="GRV-2026-1009",
        target_role="officer", target_department="Law & Order",
        target_state_ut="Punjab", target_district="Ludhiana",
    )
    create_notification(
        conn,
        "SLA Escalation Alert — Punjab (GRV-2026-1003)",
        "Dangling live electric wire in Ludhiana exceeded 12h SLA and has been escalated.",
        notif_type="alert", ticket_id="GRV-2026-1003",
        target_role="state_admin", target_state_ut="Punjab",
    )
    create_notification(
        conn,
        "National Governance Summary Ready",
        "All 28 States, 8 Union Territories & 4,144 District Officers are active. 1 SLA escalation requires review.",
        notif_type="info", ticket_id="GRV-2026-1003", target_role="admin",
    )
    conn.commit()
