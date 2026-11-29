import io, math, re
from collections import Counter
import joblib
from PIL import Image, ImageChops, ImageStat, ExifTags
from config import FAKE_RISK_HIGH_THRESHOLD, FAKE_RISK_MED_THRESHOLD
from .train_models import FAKE_MODEL_PATH, ensure_models_trained

_FAKE_PIPELINE = None

EDITING_SOFTWARE_SIGS = [
    "photoshop", "gimp", "lightroom", "canva", "snapseed", "picsart",
    "adobe", "midjourney", "dall-e", "stable diffusion", "ai generated", "illustrator",
]


def _get_fake_pipeline():
    global _FAKE_PIPELINE
    if _FAKE_PIPELINE is None:
        ensure_models_trained()
        _FAKE_PIPELINE = joblib.load(FAKE_MODEL_PATH)
    return _FAKE_PIPELINE


def compute_dhash(image_path: str, hash_size: int = 8) -> str:
    try:
        with Image.open(image_path) as img:
            gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
            pixels = list(gray.getdata())
            hex_val = 0
            for row in range(hash_size):
                offset = row * (hash_size + 1)
                for col in range(hash_size):
                    hex_val = (hex_val << 1) | (1 if pixels[offset + col] > pixels[offset + col + 1] else 0)
            return f"{hex_val:016x}"
    except Exception:
        return ""


def _text_entropy(text: str) -> float:
    if not text:
        return 0.0
    counts, n = Counter(text.lower()), len(text)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def _analyze_text_ml(title: str, description: str) -> tuple:
    """Combine trained Scikit-learn char-ngram spam/fake classifier with statistical text checks."""
    penalty, flags = 0, []
    combined = f"{title} {description}".strip()
    pipe = _get_fake_pipeline()

    # Predict probability of class 1 (Fake/Spam)
    fake_prob = float(pipe.predict_proba([combined])[0][1])
    if fake_prob >= 0.70:
        penalty += int(round(fake_prob * 65))
        flags.append(f"Scikit-learn Fake/Spam ML Classifier flagged submission ({int(fake_prob * 100)}% fake probability)")
    elif fake_prob >= 0.45:
        penalty += int(round(fake_prob * 35))
        flags.append(f"Moderate fake/spam likelihood detected by ML Classifier ({int(fake_prob * 100)}%)")

    words = re.findall(r"[a-zA-Z]+", combined)
    if len(combined) < 20 or len(words) < 4:
        penalty += 25
        flags.append("Extremely short or vague complaint description")

    if re.search(r"(.)\1{5,}", combined):
        penalty += 18
        flags.append("Repeated character spam pattern detected")

    ent = _text_entropy(combined)
    if len(combined) > 25 and ent < 2.6:
        penalty += 18
        flags.append(f"Low Shannon linguistic entropy ({ent:.2f} bits) suggesting repetitive bot text")

    return penalty, flags, round(fake_prob * 100, 1)


def _analyze_image(image_path: str, image_dhash: str, existing_complaints: list, lat, lng) -> tuple:
    penalty, flags, forensics = 0, [], {}
    if not image_path:
        return 0, [], {"status": "No image attached"}

    try:
        with Image.open(image_path) as img:
            w, h = img.size
            forensics["resolution"] = f"{w}x{h}"
            forensics["format"] = img.format

            if w < 180 or h < 180:
                penalty += 15
                flags.append(f"Very low image resolution ({w}x{h}) - possibly thumbnail or scraped")

            rgb = img.convert("RGB")
            avg_stddev = sum(ImageStat.Stat(rgb).stddev) / 3.0
            forensics["color_variance"] = round(avg_stddev, 2)
            if avg_stddev < 8.0:
                penalty += 35
                flags.append("Blank or near-uniform synthetic image uploaded")

            exif_data = img.getexif()
            software_tag = ""
            if exif_data:
                for tag_id, val in exif_data.items():
                    if ExifTags.TAGS.get(tag_id, str(tag_id)).lower() in ("software", "processingsoftware", "artist"):
                        software_tag += f" {str(val).lower()}"
                forensics["exif_present"] = True
            else:
                forensics["exif_present"] = False
                penalty += 8
                flags.append("EXIF camera metadata stripped or absent (common in screenshots/edited files)")

            for sig in EDITING_SOFTWARE_SIGS:
                if sig in software_tag:
                    penalty += 35
                    flags.append(f"Image metadata indicates editing/AI software ('{sig.title()}')")
                    forensics["editing_software"] = sig.title()
                    break

            buf = io.BytesIO()
            rgb.save(buf, "JPEG", quality=90)
            buf.seek(0)
            diff_stat = ImageStat.Stat(ImageChops.difference(rgb, Image.open(buf)))
            ela_mean = sum(diff_stat.mean) / 3.0
            ela_std = sum(diff_stat.stddev) / 3.0
            forensics["ela_mean"] = round(ela_mean, 2)
            forensics["ela_stddev"] = round(ela_std, 2)
            if ela_std > 14.0 or ela_mean > 18.0:
                penalty += 28
                flags.append(f"High Error Level Analysis (ELA) anomaly (mean={ela_mean:.1f}, std={ela_std:.1f}) - possible image splicing/manipulation")

            if image_dhash:
                for c in existing_complaints:
                    if c.get("image_hash") and bin(int(image_dhash, 16) ^ int(c["image_hash"], 16)).count("1") <= 6:
                        if lat and lng and c.get("latitude") and c.get("longitude"):
                            from .duplicate_detector import haversine_meters
                            dist = haversine_meters(lat, lng, c["latitude"], c["longitude"])
                            if dist and dist > 2000:
                                penalty += 40
                                flags.append(f"Recycled photo: matches image from {c['ticket_id']} submitted {int(dist)}m away")
                                break
                        else:
                            penalty += 15
                            flags.append(f"Identical image already used in ticket {c['ticket_id']}")
                            break
    except Exception as e:
        penalty += 25
        flags.append(f"Corrupted or unreadable image file ({str(e)[:40]})")

    return penalty, flags, forensics


def analyze_authenticity(title: str, description: str, citizen_contact: str, image_path: str, image_dhash: str, existing_complaints: list, lat=None, lng=None) -> dict:
    text_pen, text_flags, ml_fake_prob = _analyze_text_ml(title, description)
    img_pen, img_flags, forensics = _analyze_image(image_path, image_dhash, existing_complaints, lat, lng)
    total_penalty = text_pen + img_pen
    flags = text_flags + img_flags

    if citizen_contact:
        recent_same = [c for c in existing_complaints[:15] if (c.get("citizen_contact") or "").lower() == citizen_contact.lower()]
        if len(recent_same) >= 4:
            total_penalty += 20
            flags.append(f"High submission velocity: {len(recent_same)} recent tickets from same contact")

    score = max(0, min(100, 100 - total_penalty))
    risk = "High" if score < FAKE_RISK_HIGH_THRESHOLD else ("Medium" if score < FAKE_RISK_MED_THRESHOLD else "Low")
    return {
        "authenticity_score": score,
        "fake_risk_level": risk,
        "ml_fake_probability": ml_fake_prob,
        "forensic_flags": flags,
        "image_forensics": forensics,
    }
