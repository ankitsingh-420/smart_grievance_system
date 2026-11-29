import re
import joblib
import numpy as np
from .train_models import PRIORITY_MODEL_PATH, ensure_models_trained

_PRIORITY_PIPELINE = None

PRIORITY_WEIGHTS = {"Critical": 95, "High": 72, "Medium": 45, "Low": 18}
SAFETY_TRIGGERS = [
    "electric shock", "dangling wire", "short circuit", "fire", "collapse",
    "open manhole", "dengue", "epidemic", "contaminated", "children",
    "primary school", "hospital", "elderly", "accident", "unsafe", "danger",
]


def _get_priority_pipeline():
    global _PRIORITY_PIPELINE
    if _PRIORITY_PIPELINE is None:
        ensure_models_trained()
        _PRIORITY_PIPELINE = joblib.load(PRIORITY_MODEL_PATH)
    return _PRIORITY_PIPELINE


def analyze_sentiment_and_priority(title: str, description: str) -> dict:
    """Predict urgency priority and distress score using trained Scikit-learn model."""
    text = f"{title}. {description}".strip()
    lower = text.lower()
    pipe = _get_priority_pipeline()

    probs = pipe.predict_proba([text])[0]
    classes = list(pipe.classes_)
    prob_map = {cls: float(p) for cls, p in zip(classes, probs)}

    # Expected urgency score from class probability distribution
    urgency_score = int(round(sum(prob_map.get(k, 0.0) * w for k, w in PRIORITY_WEIGHTS.items())))

    # Detect explicit public-safety triggers for explainability & safety boost
    triggers = [t for t in SAFETY_TRIGGERS if re.search(r"\b" + re.escape(t) + r"\b", lower)]
    if len(triggers) >= 2:
        urgency_score = min(98, urgency_score + 12)
    elif len(triggers) == 1:
        urgency_score = min(96, urgency_score + 6)

    if urgency_score >= 78:
        priority = "Critical"
        sentiment_label = "High Distress / Public Safety Alert"
        polarity = round(-0.70 - (urgency_score - 78) * 0.012, 2)
    elif urgency_score >= 56:
        priority = "High"
        sentiment_label = "Distressed / Urgent"
        polarity = round(-0.45 - (urgency_score - 56) * 0.01, 2)
    elif urgency_score >= 34:
        priority = "Medium"
        sentiment_label = "Dissatisfied / Negative"
        polarity = round(-0.18 - (urgency_score - 34) * 0.01, 2)
    else:
        priority = "Low"
        sentiment_label = "Neutral / Routine"
        polarity = round(0.10 - urgency_score * 0.004, 2)

    return {
        "priority": priority,
        "priority_score": max(10, min(100, urgency_score)),
        "sentiment_score": max(-1.0, min(1.0, polarity)),
        "sentiment_label": sentiment_label,
        "urgency_triggers": triggers[:6],
        "model": "Scikit-learn TF-IDF + LogisticRegression",
        "class_probabilities": {k: round(v, 3) for k, v in prob_map.items()},
    }
