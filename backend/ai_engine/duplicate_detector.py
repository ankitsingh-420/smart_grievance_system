import math
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from config import DUPLICATE_THRESHOLD


def haversine_meters(lat1, lng1, lat2, lng2):
    if None in (lat1, lng1, lat2, lng2):
        return None
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def hamming_distance(hash1: str, hash2: str) -> int:
    if not hash1 or not hash2 or len(hash1) != len(hash2):
        return 64
    return bin(int(hash1, 16) ^ int(hash2, 16)).count("1")


def detect_duplicates(title: str, description: str, department: str, lat, lng, image_dhash: str, existing_complaints: list) -> dict:
    """Detect duplicates using Scikit-learn TF-IDF cosine similarity + GPS Haversine + Image dHash."""
    active = [c for c in existing_complaints if c.get("status") != "Rejected (Fake)"]
    if not active:
        return {"is_duplicate": False, "duplicate_score": 0.0, "duplicate_of": None, "matched_title": None, "details": {}}

    incoming_text = f"{title} {description}".strip()
    corpus = [incoming_text] + [f"{c['title']} {c['description']}" for c in active]

    try:
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
        matrix = vec.fit_transform(corpus)
        text_sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
    except ValueError:
        text_sims = [0.0] * len(active)

    best_match, best_score, best_details = None, 0.0, {}
    for idx, c in enumerate(active):
        text_sim = float(text_sims[idx])
        dist_m = haversine_meters(lat, lng, c.get("latitude"), c.get("longitude"))
        if dist_m is not None:
            geo_sim = 1.0 if dist_m <= 150 else (0.75 if dist_m <= 500 else (0.35 if dist_m <= 1500 else 0.0))
        else:
            geo_sim = 0.25 if c.get("department") == department else 0.0

        dept_bonus = 0.10 if c.get("department") == department else 0.0
        img_sim = 0.0
        if image_dhash and c.get("image_hash"):
            hd = hamming_distance(image_dhash, c["image_hash"])
            img_sim = 1.0 if hd <= 6 else (0.6 if hd <= 12 else 0.0)

        combined = min(1.0, 0.55 * text_sim + 0.25 * geo_sim + dept_bonus + (0.25 * img_sim if img_sim > 0 else 0.0))
        if combined > best_score:
            best_score, best_match = combined, c
            best_details = {
                "text_similarity": round(text_sim * 100, 1),
                "distance_meters": dist_m,
                "image_match": img_sim > 0.5,
            }

    is_dup = bool(best_match and best_score >= DUPLICATE_THRESHOLD)
    return {
        "is_duplicate": is_dup,
        "duplicate_score": round(best_score * 100, 1),
        "duplicate_of": best_match["ticket_id"] if is_dup else None,
        "matched_title": best_match["title"] if is_dup else None,
        "details": best_details,
    }
