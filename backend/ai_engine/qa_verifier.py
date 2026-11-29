"""
AI-Assisted Quality Assurance & Before/After Image Work Verification.
Validates whether an officer's resolution remarks and 'After Work' photo genuinely
resolve the citizen's original grievance.
"""
import os
from PIL import Image, ImageChops, ImageStat
from .fake_detector import compute_dhash
from .duplicate_detector import hamming_distance
from .llm_client import call_llm, get_llm_status, _extract_json


def verify_work_closure(ticket: dict, resolution_notes: str, before_img_path: str = None, after_img_path: str = None) -> dict:
    """Run AI QA closure validation and Before/After image verification."""
    notes = (resolution_notes or "").strip()
    score = 82
    flags = []

    # 1. Resolution Consistency Text Check
    if len(notes) < 15:
        score -= 28
        flags.append("Resolution remarks are too brief (<15 chars) for audit verification.")
    else:
        action_words = ["repaired", "cleaned", "cleared", "restored", "patched", "replaced", "inspected", "dispatched", "fixed", "released", "removed", "resurfaced", "fogging", "completed", "resolved"]
        if any(w in notes.lower() for w in action_words):
            score += 8
        else:
            score -= 10
            flags.append("Resolution note lacks specific corrective action verbs.")

    # 2. Before vs. After Image Work Verification
    image_verdict = "No after-work photo uploaded"
    if after_img_path and os.path.exists(after_img_path):
        try:
            after_hash = compute_dhash(after_img_path)
            with Image.open(after_img_path) as img_after:
                rgb_after = img_after.convert("RGB")
                std_after = sum(ImageStat.Stat(rgb_after).stddev) / 3.0
                if std_after < 8.0:
                    score -= 35
                    flags.append("After-work photo appears blank or synthetic.")
                    image_verdict = "Suspicious blank after-work image"
                else:
                    score += 8
                    image_verdict = "Valid after-work photo attached"

            if before_img_path and os.path.exists(before_img_path):
                before_hash = compute_dhash(before_img_path)
                hd = hamming_distance(before_hash, after_hash)
                if hd <= 3:
                    score -= 40
                    flags.append("Before & After photos are virtually identical (dHash diff <= 3) — possible false closure!")
                    image_verdict = "ALERT: Identical before/after photo detected"
                else:
                    score += 10
                    image_verdict = f"Visual change confirmed between Before & After photos (dHash diff={hd})"
        except Exception as e:
            score -= 15
            flags.append(f"After-work image unreadable: {str(e)[:40]}")

    # 3. Optional Live LLM / Vision QA Verification
    llm_status = get_llm_status()
    if llm_status["enabled"]:
        sys_prompt = (
            "You are an AI Government Quality Assurance Auditor. Return ONLY valid JSON with keys: "
            "qa_score (int 0-100), closure_consistent (bool), audit_note (1 concise sentence)."
        )
        user_prompt = (
            f"Original Complaint: {ticket.get('title')} — {ticket.get('description')}\n"
            f"Officer Resolution Note: {notes}\n"
            f"After-Work Photo Attached: {'Yes (inspect visually to see if the area looks clean/repaired)' if after_img_path else 'No'}"
        )
        raw = call_llm(user_prompt, system_instruction=sys_prompt, image_path=after_img_path, json_mode=True)
        parsed = _extract_json(raw)
        if parsed and isinstance(parsed.get("qa_score"), (int, float)):
            score = int(round(0.6 * parsed["qa_score"] + 0.4 * score))
            if parsed.get("audit_note"):
                flags.insert(0, f"LLM QA Audit: {parsed['audit_note']}")

    score = max(10, min(100, score))
    if score >= 80:
        qa_status = "Verified Closure"
    elif score >= 55:
        qa_status = "Needs Supervisory Audit"
    else:
        qa_status = "Suspicious Closure Flagged"

    return {
        "qa_score": score,
        "qa_status": qa_status,
        "image_verdict": image_verdict,
        "qa_notes": "; ".join(flags) if flags else "Resolution remarks and evidence passed automated AI Quality Assurance.",
    }
