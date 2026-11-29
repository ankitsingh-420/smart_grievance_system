import re
import joblib
import numpy as np
from config import DEPARTMENTS, PRIORITY_SLA_HOURS
from .train_models import DEPT_MODEL_PATH, ensure_models_trained

SUBCATEGORY_MAP = {
    "Municipal Engineering & Drainage": "Drainage & Stormwater Management",
    "Roads & Public Works (PWD)": "Road Repair & Traffic Infrastructure",
    "Electricity & Street Lighting": "Power Distribution & Street Illumination",
    "Water Supply & Sanitation": "Potable Water & Solid Waste Management",
    "Public Health & Safety": "Civic Health & Vector Control",
    "Social Welfare & Pensions": "Citizen Entitlements & Benefit Disbursement",
    "Law & Order": "Policing, Public Safety & Civic Security",
    "General Administration": "General Civic Redressal",
}

_DEPT_PIPELINE = None


def _get_dept_pipeline():
    global _DEPT_PIPELINE
    if _DEPT_PIPELINE is None:
        ensure_models_trained()
        _DEPT_PIPELINE = joblib.load(DEPT_MODEL_PATH)
    return _DEPT_PIPELINE


def extract_entities(text: str, location_text: str = "") -> dict:
    combined = f"{text} {location_text}"
    ward_match = re.search(r"\b(ward\s+\d+|sector\s+\d+[a-z]?|zone\s+[a-z0-9]+|block\s+[a-z0-9]+)\b", combined, re.I)
    ward = ward_match.group(1).title() if ward_match else "Central Zone"

    duration_match = re.search(
        r"\b(for|since|over|past)\s+(\d+|one|two|three|four|five|six|several|many)\s+(day|days|week|weeks|month|months|hour|hours)\b",
        combined, re.I,
    )
    duration = duration_match.group(0) if duration_match else None

    landmarks = []
    for lm in ["primary school", "school", "hospital", "college", "market", "bus stand", "railway station", "temple", "park", "highway", "chowk", "colony", "nagar"]:
        if re.search(r"\b" + re.escape(lm) + r"\b", combined, re.I):
            landmarks.append(lm.title())

    return {"ward": ward, "duration": duration, "landmarks": landmarks[:4]}


def _top_tfidf_terms(pipeline, text: str, top_k: int = 5) -> list:
    vec = pipeline.named_steps["tfidf"]
    x = vec.transform([text])
    if x.nnz == 0:
        return []
    feature_names = vec.get_feature_names_out()
    order = np.argsort(x.data)[::-1][:top_k]
    return [str(feature_names[x.indices[i]]) for i in order]


def classify_and_route(title: str, description: str, location_text: str = "", priority: str = "Medium") -> dict:
    """Classify grievance department using trained Scikit-learn TF-IDF + LogisticRegression model."""
    text = f"{title}. {description}".strip()
    pipe = _get_dept_pipeline()

    probs = pipe.predict_proba([text])[0]
    classes = pipe.classes_
    best_idx = int(np.argmax(probs))
    best_dept = str(classes[best_idx])
    confidence = round(float(probs[best_idx]), 2)

    # Fallback to General Administration if model confidence is very low
    if confidence < 0.25:
        best_dept = "General Administration"

    top_terms = _top_tfidf_terms(pipe, text, top_k=6)
    entities = extract_entities(text, location_text)
    dept_info = DEPARTMENTS[best_dept]
    sla_hours = PRIORITY_SLA_HOURS.get(priority, dept_info["base_sla_hours"])

    return {
        "department": best_dept,
        "department_code": dept_info["code"],
        "subcategory": SUBCATEGORY_MAP[best_dept],
        "zonal_office": f"{dept_info['zonal_office']} ({entities['ward']})",
        "assigned_officer": dept_info["officer"],
        "officer_email": dept_info["email"],
        "confidence": confidence,
        "model": "Scikit-learn TF-IDF + LogisticRegression",
        "matched_keywords": top_terms,
        "entities": entities,
        "sla_hours": sla_hours,
    }
