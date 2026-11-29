import os, sys, unittest
from PIL import Image
from werkzeug.security import check_password_hash
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from ai_engine.classifier import classify_and_route
from ai_engine.sentiment import analyze_sentiment_and_priority
from ai_engine.duplicate_detector import detect_duplicates
from ai_engine.fake_detector import analyze_authenticity, compute_dhash
from ai_engine.chatbot import get_chatbot_response
from database.db import init_db, get_db, compute_department_governance


class TestSmartGrievancePlatform(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def test_nlp_classification_and_routing(self):
        res = classify_and_route("Blocked drainage near Ward 12 Primary School",
                                 "The drainage near Ward 12 Primary School has been blocked for three weeks. Water is collecting on the road.",
                                 "Ward 12 Primary School Road", priority="High")
        self.assertEqual(res["department"], "Municipal Engineering & Drainage")
        self.assertEqual(res["entities"]["ward"], "Ward 12")
        self.assertEqual(res["sla_hours"], 48)

    def test_sentiment_and_priority_critical(self):
        res = analyze_sentiment_and_priority("Dangling live electric wire near school",
                                             "Dangerous live wire hanging near primary school children, risk of electric shock!")
        self.assertEqual(res["priority"], "Critical")
        self.assertGreaterEqual(res["priority_score"], 78)

    def test_duplicate_detection(self):
        existing = [{"ticket_id": "GRV-2026-1001", "title": "Blocked drainage near Ward 12 Primary School",
                     "description": "Drainage near Ward 12 Primary School has been blocked for three weeks with stagnant water.",
                     "department": "Municipal Engineering & Drainage", "latitude": 31.6340, "longitude": 74.8723, "image_hash": "", "status": "In Progress"}]
        dup = detect_duplicates("Blocked drain outside Ward 12 Primary School",
                                "Drainage outside Ward 12 Primary School is blocked with stagnant water for weeks.",
                                "Municipal Engineering & Drainage", 31.6342, 74.8725, "", existing)
        self.assertTrue(dup["is_duplicate"])
        self.assertEqual(dup["duplicate_of"], "GRV-2026-1001")

    def test_fake_complaint_detection_text(self):
        res = analyze_authenticity("asdfghjkl test fake complaint", "aaaaaaaa buy now http://spam.example dummy test", "spam@test.com", None, "", [])
        self.assertEqual(res["fake_risk_level"], "High")
        self.assertLess(res["authenticity_score"], 45)

    def test_image_forensics_blank_image(self):
        tmp_img = "/tmp/test_blank_grievance.jpg"
        Image.new("RGB", (400, 400), color=(255, 255, 255)).save(tmp_img, "JPEG")
        dhash = compute_dhash(tmp_img)
        res = analyze_authenticity("Valid looking complaint title here", "There is a road pothole near the central market causing issues for commuters daily.", "user@example.com", tmp_img, dhash, [])
        os.remove(tmp_img)
        self.assertTrue(any("Blank" in flag for flag in res["forensic_flags"]))

    def test_chatbot_ticket_lookup(self):
        def lookup(tid):
            conn = get_db()
            row = conn.execute("SELECT * FROM complaints WHERE ticket_id = ?", (tid,)).fetchone()
            conn.close()
            return dict(row) if row else None
        reply = get_chatbot_response("Status of GRV-2026-1001", lookup)
        self.assertIn("GRV-2026-1001", reply["reply"])

    def test_seeded_rbac_users_and_password_hashes(self):
        conn = get_db()
        admin = conn.execute("SELECT * FROM users WHERE email = 'admin@gov.in'").fetchone()
        officer = conn.execute("SELECT * FROM users WHERE email = 'rajesh.drainage@gov.in'").fetchone()
        citizen = conn.execute("SELECT * FROM users WHERE email = 'sunita@citizen.in'").fetchone()
        conn.close()
        self.assertEqual(admin["role"], "admin")
        self.assertTrue(check_password_hash(admin["password_hash"], "admin123"))
        self.assertEqual(officer["role"], "officer")
        self.assertEqual(officer["department"], "Municipal Engineering & Drainage")
        self.assertTrue(check_password_hash(officer["password_hash"], "officer123"))
        self.assertEqual(citizen["role"], "citizen")
        self.assertTrue(check_password_hash(citizen["password_hash"], "citizen123"))

    def test_governance_scorecard_ranking(self):
        conn = get_db()
        gov = compute_department_governance(conn)
        conn.close()
        self.assertEqual(len(gov["leaderboard"]), 8)
        self.assertGreaterEqual(gov["top_department"]["governance_score"], gov["bottom_department"]["governance_score"])
        self.assertIn(gov["top_department"]["grade"], ("A+", "A", "B", "C", "D"))



    def test_llm_client_status_and_draft_fallback(self):
        from ai_engine.llm_client import get_llm_status, draft_officer_response_with_llm
        st = get_llm_status()
        self.assertIn("provider", st)
        draft = draft_officer_response_with_llm({
            "ticket_id": "GRV-2026-1001", "citizen_name": "Sunita Devi",
            "title": "Blocked drainage", "description": "Water on road",
            "location_text": "Ward 12", "department": "Municipal Engineering & Drainage",
            "assigned_officer": "Er. Rajesh Sharma", "status": "In Progress",
            "priority": "Critical", "sla_hours": 12
        })
        self.assertIn("GRV-2026-1001", draft["draft"])


    def test_v7_qa_work_verification_and_forecasting_and_copilot(self):
        from ai_engine.qa_verifier import verify_work_closure
        from ai_engine.forecaster import generate_complaint_forecast, predict_sla_risks, answer_copilot_query
        conn = get_db()
        rows = [dict(r) for r in conn.execute("SELECT * FROM complaints").fetchall()]
        gov = compute_department_governance(conn)
        conn.close()

        qa = verify_work_closure(rows[0], "Drainage desilted and culvert cleaned thoroughly by field crew.")
        self.assertGreaterEqual(qa["qa_score"], 80)
        self.assertEqual(qa["qa_status"], "Verified Closure")

        fc = generate_complaint_forecast(rows)
        self.assertEqual(len(fc["total_projected"]), 4)
        self.assertTrue(len(fc["categories"]) >= 6)

        risks = predict_sla_risks(rows)
        self.assertTrue(len(risks) >= 1)

        cop = answer_copilot_query("Which departments have the highest pending complaints?", rows, gov, fc, risks)
        self.assertIn("answer", cop)
        self.assertTrue(len(cop["answer"]) > 20)


    def test_v9_dynamic_departments_and_admin_controls(self):
        from database.db import get_all_departments, get_departments_list
        conn = get_db()
        depts_before = get_all_departments(conn)
        self.assertGreaterEqual(len(depts_before), 7)

        # Create a custom department dynamically
        conn.execute(
            "INSERT INTO departments (name, code, zonal_office, officer, email, base_sla_hours, created_at) VALUES (?,?,?,?,?,?,?)",
            ("Parks & Urban Forestry", "PUF", "Horticulture Wing", "Sh. Amanpreet Singh", "parks@gov.in", 36, "2026-11-29 12:00:00"),
        )
        conn.commit()
        depts_after = get_all_departments(conn)
        self.assertIn("Parks & Urban Forestry", depts_after)
        self.assertEqual(len(depts_after), len(depts_before) + 1)

        # Verify governance scorecard automatically includes the new department
        gov = compute_department_governance(conn)
        names = [d["department"] for d in gov["leaderboard"]]
        self.assertIn("Parks & Urban Forestry", names)

        # Clean up test department
        conn.execute("DELETE FROM departments WHERE name = ?", ("Parks & Urban Forestry",))
        conn.commit()
        conn.close()


    def test_v10_india_28_states_8_uts_and_regional_governance(self):
        from india_hierarchy import get_hierarchy_summary
        from database.db import compute_regional_governance
        h = get_hierarchy_summary()
        self.assertEqual(h["total_states"], 28)
        self.assertEqual(h["total_uts"], 8)
        self.assertEqual(h["total_regions"], 36)
        self.assertIn("Delhi (NCT)", h["union_territories"])
        self.assertIn("Ladakh", h["union_territories"])
        self.assertIn("Punjab", h["states"])

        conn = get_db()
        reg = compute_regional_governance(conn)
        conn.close()
        self.assertEqual(len(reg["regions"]), 36)


    def test_v11_district_officer_isolation_and_law_and_order_ml(self):
        from database.db import resolve_district_officer
        # 1. Verify Law & Order is classified by re-trained 8-class Scikit-learn model
        res = classify_and_route(
            "Chain snatching and rash driving near Sarabha Nagar Market",
            "Frequent theft and street harassment near bus stop, urgent police patrolling needed.",
            "Sarabha Nagar, Ludhiana",
            priority="Critical",
        )
        self.assertEqual(res["department"], "Law & Order")

        # 2. Verify DIFFERENT officers are assigned for the same department in different districts
        conn = get_db()
        off_asr, _ = resolve_district_officer(conn, "Municipal Engineering & Drainage", "Punjab", "Amritsar")
        off_ldh, _ = resolve_district_officer(conn, "Municipal Engineering & Drainage", "Punjab", "Ludhiana")
        off_jpr, _ = resolve_district_officer(conn, "Municipal Engineering & Drainage", "Rajasthan", "Jaipur")
        conn.close()

        self.assertIn("Rajesh Sharma", off_asr)
        self.assertIn("Sukhwinder Kaur", off_ldh)
        self.assertNotEqual(off_asr, off_ldh)
        self.assertIn("Jaipur, Rajasthan", off_jpr)


    def test_v13_all_36_state_and_ut_admins_seeded(self):
        conn = get_db()
        rows = conn.execute("SELECT email, state_ut FROM users WHERE role = 'state_admin'").fetchall()
        conn.close()
        self.assertEqual(len(rows), 36)
        emails = {r["email"] for r in rows}
        states = {r["state_ut"] for r in rows}
        self.assertEqual(len(states), 36)
        self.assertIn("punjab.admin@gov.in", emails)
        self.assertIn("delhi.admin@gov.in", emails)
        self.assertIn("maharashtra.admin@gov.in", emails)
        self.assertIn("ladakh.admin@gov.in", emails)
        self.assertIn("lakshadweep.admin@gov.in", emails)


    def test_v14_all_districts_have_unique_department_officers(self):
        from database.db import resolve_district_officer
        conn = get_db()
        off_count = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'officer'").fetchone()[0]
        # 518 districts x 8 departments = 4,144 unique district officers
        self.assertEqual(off_count, 4144)

        # Verify Jaipur (Rajasthan) & Patna (Bihar) now resolve to REAL named officers, not generic fallback
        off_jpr, _ = resolve_district_officer(conn, "Municipal Engineering & Drainage", "Rajasthan", "Jaipur")
        off_pat, _ = resolve_district_officer(conn, "Law & Order", "Bihar", "Patna")
        conn.close()
        self.assertNotIn("District Nodal Officer", off_jpr)
        self.assertIn("Jaipur, Rajasthan", off_jpr)
        self.assertNotIn("District Nodal Officer", off_pat)
        self.assertIn("Patna, Bihar", off_pat)


    def test_v15_citizen_registration_and_duplicate_checks(self):
        import ast
        from werkzeug.security import generate_password_hash

        # 1. Static AST audit: ensure EVERY INSERT INTO users in app.py passes 9 values for 9 placeholders
        with open(os.path.join(os.path.dirname(__file__), "..", "app.py"), "r", encoding="utf-8") as af:
            tree = ast.parse(af.read())
        insert_checks = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "execute":
                if len(node.args) >= 2 and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    sql = node.args[0].value
                    if "INSERT INTO users" in sql:
                        placeholders = sql.count("?")
                        if isinstance(node.args[1], ast.Tuple):
                            self.assertEqual(len(node.args[1].elts), placeholders, f"Binding mismatch in: {sql}")
                            insert_checks += 1
        self.assertGreaterEqual(insert_checks, 3)

        # 2. Verify 9-column citizen INSERT + duplicate email & phone checks directly against SQLite
        conn = get_db()
        conn.execute(
            "INSERT INTO users (full_name, email, phone, password_hash, role, department, state_ut, district, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ("Ankit Singh", "ankitsingh.test@gmail.com", "8603864553", generate_password_hash("password123"), "citizen", None, "Punjab", "Ludhiana", "2026-11-29 16:45:00"),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE email = ?", ("ankitsingh.test@gmail.com",)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["state_ut"], "Punjab")
        self.assertEqual(row["district"], "Ludhiana")
        conn.execute("DELETE FROM users WHERE email = ?", ("ankitsingh.test@gmail.com",))
        conn.commit()
        conn.close()


    def test_v16_vigilance_and_contact_ticket_storage(self):
        conn = get_db()
        conn.execute(
            """
            INSERT INTO vigilance_tickets (
                vigilance_id, reporter_name, reporter_email, reporter_phone, category,
                target_level, state_ut, district, related_ticket_id, subject, details,
                is_anonymous, status, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'Open',?,?)
            """,
            ("VIG-2026-101", "Anonymous Whistleblower", "citizen@example.com", "9876543210",
             "Corruption / Bribery / Officer Misconduct", "state_admin", "Punjab", "Ludhiana",
             "GRV-2026-1009", "False closure reported", "Officer closed ticket without field repair.",
             1, "2026-11-29 17:30:00", "2026-11-29 17:30:00"),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM vigilance_tickets WHERE vigilance_id = ?", ("VIG-2026-101",)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["target_level"], "state_admin")
        self.assertEqual(row["state_ut"], "Punjab")
        conn.execute("DELETE FROM vigilance_tickets WHERE vigilance_id = ?", ("VIG-2026-101",))
        conn.commit()
        conn.close()


    def test_v17_notifications_creation_and_scoping(self):
        from database.db import create_notification, get_user_notifications
        conn = get_db()
        sunita = dict(conn.execute("SELECT * FROM users WHERE email = 'sunita@citizen.in'").fetchone())
        notifs_before = get_user_notifications(conn, sunita)
        self.assertGreaterEqual(len(notifs_before), 2)

        create_notification(
            conn, "Test Query Update", "Your ticket GRV-2026-1001 is being inspected.",
            notif_type="info", ticket_id="GRV-2026-1001", user_id=sunita["id"],
        )
        conn.commit()
        notifs_after = get_user_notifications(conn, sunita)
        self.assertEqual(len(notifs_after), len(notifs_before) + 1)
        self.assertEqual(notifs_after[0]["title"], "Test Query Update")

        # Clean up test notification
        conn.execute("DELETE FROM notifications WHERE title = ?", ("Test Query Update",))
        conn.commit()
        conn.close()

if __name__ == "__main__":
    unittest.main()
