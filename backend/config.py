import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "grievance_portal.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB max image upload
SECRET_KEY = os.environ.get("SECRET_KEY", "smart-grievance-secret-key-2026")

DEPARTMENTS = {
    "Municipal Engineering & Drainage": {
        "code": "MED",
        "zonal_office": "Municipal Engineering Division",
        "officer": "Er. Rajesh Sharma (Zonal Engineer)",
        "email": "drainage.zonal@gov.in",
        "base_sla_hours": 48,
    },
    "Roads & Public Works (PWD)": {
        "code": "PWD",
        "zonal_office": "Public Works & Highways Division",
        "officer": "Er. Kavita Verma (Executive Engineer)",
        "email": "pwd.roads@gov.in",
        "base_sla_hours": 72,
    },
    "Electricity & Street Lighting": {
        "code": "ESL",
        "zonal_office": "Electrical & Power Distribution Wing",
        "officer": "Er. Harpreet Singh (Assistant Engineer)",
        "email": "power.lighting@gov.in",
        "base_sla_hours": 24,
    },
    "Water Supply & Sanitation": {
        "code": "WSS",
        "zonal_office": "Jal Board & Sanitation Directorate",
        "officer": "Sh. Manish Gupta (Sanitation Officer)",
        "email": "water.sanitation@gov.in",
        "base_sla_hours": 36,
    },
    "Public Health & Safety": {
        "code": "PHS",
        "zonal_office": "Municipal Health & Safety Cell",
        "officer": "Dr. Ananya Nair (Chief Health Officer)",
        "email": "health.safety@gov.in",
        "base_sla_hours": 24,
    },
    "Social Welfare & Pensions": {
        "code": "SWP",
        "zonal_office": "Department of Social Welfare",
        "officer": "Smt. Meera Deshmukh (Welfare Officer)",
        "email": "welfare.pensions@gov.in",
        "base_sla_hours": 96,
    },
        "Law & Order": {
        "code": "LAW",
        "zonal_office": "Directorate of Law, Order & Civic Security",
        "officer": "District Superintendent / Nodal Officer (Law & Order)",
        "email": "law.order@gov.in",
        "base_sla_hours": 24,
    },
    "General Administration": {
        "code": "GEN",
        "zonal_office": "Central Grievance Cell",
        "officer": "Sh. Vikramjit Gill (Nodal Officer)",
        "email": "nodal.grievance@gov.in",
        "base_sla_hours": 72,
    },
}

PRIORITY_SLA_HOURS = {
    "Critical": 12,
    "High": 48,
    "Medium": 72,
    "Low": 120,
}

DUPLICATE_THRESHOLD = 0.62
FAKE_RISK_HIGH_THRESHOLD = 45
FAKE_RISK_MED_THRESHOLD = 70
