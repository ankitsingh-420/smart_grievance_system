"""
Training pipeline for Smart Grievance Redressal & Fake Complaint Detection System.
Trains and evaluates 3 Scikit-learn ML pipelines:
  1. Department Classifier (TF-IDF word n-grams + LogisticRegression)
  2. Urgency / Priority Classifier (TF-IDF word n-grams + LogisticRegression)
  3. Fake / Spam Text Classifier (TF-IDF char_wb n-grams + LogisticRegression)

Run standalone: python -m ai_engine.train_models
"""
import json
import os
import random
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
DEPT_MODEL_PATH = os.path.join(MODELS_DIR, "department_classifier.joblib")
PRIORITY_MODEL_PATH = os.path.join(MODELS_DIR, "priority_classifier.joblib")
FAKE_MODEL_PATH = os.path.join(MODELS_DIR, "fake_text_classifier.joblib")
METRICS_PATH = os.path.join(MODELS_DIR, "metrics.json")

LOCATIONS = [
    "Ward 12 Primary School", "Sector 4 Market", "Ward 7 Green Avenue", "Hall Gate Chowk",
    "Ward 3 Colony", "Main GT Road", "Civil Hospital Road", "Bus Stand Crossing",
    "Model Town Block B", "Ranjit Avenue Sector 2", "Railway Station Road", "Old City Bazaar",
    "Ward 9 Industrial Area", "Subhash Nagar Lane 3", "Gandhi Park Road", "Central Zone",
]

DURATIONS = [
    "for three weeks", "for 5 days", "since last month", "for two weeks",
    "since yesterday", "for over 10 days", "for 3 months", "since morning",
]

DEPT_TEMPLATES = {
    "Municipal Engineering & Drainage": [
        "The drainage near {loc} has been blocked {dur} and dirty water is collecting on the road.",
        "Severe waterlogging and choked sewer line outside {loc} making it impossible to walk.",
        "Open manhole and overflowing sewage gutter near {loc} causing foul smell and danger.",
        "Stormwater drain collapsed near {loc} flooding nearby houses after light rain.",
        "Blocked nallah and stagnant drainage water at {loc} {dur}.",
        "Sewerage pipe burst near {loc}, wastewater entering residential street.",
        "Culvert drainage is completely jammed near {loc} and water is not draining.",
        "Overflowing septic drain near {loc} creating unhygienic swamp conditions.",
    ],
    "Roads & Public Works (PWD)": [
        "Deep potholes on the main road near {loc} causing traffic jams and accidents.",
        "Broken asphalt road and damaged footpath near {loc} {dur}.",
        "Traffic signal at {loc} is non-functional causing daily collisions.",
        "Damaged road divider and unmarked speed breaker near {loc} risking two-wheeler riders.",
        "Highway pavement near {loc} has completely eroded with huge craters.",
        "Bridge approach road near {loc} has cracked badly and needs urgent tar resurfacing.",
        "Unfinished PWD road construction debris blocking commuters at {loc}.",
        "Street surface near {loc} is full of potholes and gravel after repairs were abandoned.",
    ],
    "Electricity & Street Lighting": [
        "Streetlights near {loc} have been dead {dur} leaving the entire stretch in darkness.",
        "Dangling live electric wire hanging dangerously low near {loc} risking electrocution.",
        "Frequent unscheduled power cuts and voltage fluctuations at {loc} {dur}.",
        "Transformer sparking and emitting smoke near {loc}, short circuit hazard!",
        "Electric pole leaning dangerously onto the road near {loc} after windstorm.",
        "Complete blackout in residential lane near {loc} due to blown feeder fuse.",
        "Faulty street lamps and exposed junction box near {loc} unsafe for pedestrians.",
        "Electricity meter burnt and power outage continuing at {loc} {dur}.",
    ],
    "Water Supply & Sanitation": [
        "Contaminated muddy drinking water coming through taps in {loc} {dur}.",
        "Complete water supply outage with no potable water at {loc} {dur}.",
        "Huge garbage dump and overflowing dustbins uncollected near {loc} {dur}.",
        "Leaking main drinking water pipeline wasting thousands of liters near {loc}.",
        "No municipal sweeping or solid waste collection in {loc} {dur}.",
        "Dirty foul-smelling water in domestic supply at {loc} causing stomach infections.",
        "Water tanker not arriving at {loc} despite severe summer water shortage.",
        "Rotting trash and plastic waste piled up outside {loc} blocking sanitation access.",
    ],
    "Public Health & Safety": [
        "Severe mosquito breeding and rising dengue cases near {loc} {dur}.",
        "Government clinic and hospital near {loc} facing shortage of doctors and medicines.",
        "Aggressive stray dog pack attacking pedestrians and children near {loc}.",
        "Food adulteration and unhygienic meat shop operating illegally near {loc}.",
        "Toxic smoke and air pollution from illegal burning near {loc} causing breathing issues.",
        "Malaria outbreak fear due to stagnant waste near {loc}, fogging urgently needed.",
        "Emergency ambulance access blocked and public health hazard near {loc}.",
        "Loud industrial noise pollution at night near {loc} disturbing patients and elderly.",
    ],
    "Social Welfare & Pensions": [
        "Old age senior citizen pension not credited to bank account at {loc} {dur}.",
        "Ration card renewal and subsidized grain distribution delayed at {loc} {dur}.",
        "Widow pension application pending verification at {loc} office {dur}.",
        "Student scholarship disbursement stuck despite Aadhaar KYC completion near {loc}.",
        "Disability allowance and BPL welfare scheme benefits stopped without notice at {loc}.",
        "Incorrect rejection of senior citizen welfare certificate at {loc} center.",
        "Subsidy amount under social welfare scheme not transferred via DBT at {loc}.",
        "Pending widow and elderly pension arrears for multiple months at {loc}.",
    ],
        "Law & Order": [
        "Frequent chain snatching and street theft incidents near {loc} {dur}, urgent police patrolling needed.",
        "Illegal liquor vending and late-night rowdyism creating unsafe environment near {loc}.",
        "Traffic chaos, rash driving, and illegal parking blocking emergency vehicles near {loc}.",
        "Harassment of women and students near {loc} bus stop, requesting CCTV and beat constables.",
        "Vandalism of public property and gang fights reported near {loc} {dur}.",
        "Illegal encroachment and extortion threats against small shopkeepers near {loc}.",
        "Cyber fraud and local touts cheating senior citizens outside {loc} office.",
        "Loudspeaker nuisance and violent dispute disturbing peace in residential colony near {loc}.",
    ],
    "General Administration": [
        "Birth certificate correction request pending at municipal office near {loc} {dur}.",
        "Property tax portal showing wrong assessment bill for residence at {loc}.",
        "Encroachment on public park and community hall premises near {loc}.",
        "Staff absenteeism and delayed counter service at citizen facilitation center in {loc}.",
        "RTI application and grievance acknowledgement unanswered at {loc} office {dur}.",
        "Unauthorized commercial hoarding erected on government land near {loc}.",
        "Request for new community library reading room and public bench at {loc}.",
        "Delay in trade license renewal and municipal NOC verification at {loc}.",
    ],
}

PRIORITY_TEMPLATES = {
    "Critical": [
        "Dangling live electric wire near {loc} primary school, children at risk of electric shock!",
        "Open manhole and overflowing sewage near {loc} hospital, life threatening accident hazard!",
        "Transformer caught fire and sparking near {loc} market, emergency danger!",
        "Contaminated drinking water in {loc} making elderly and children violently sick!",
        "Bridge wall collapsed near {loc} causing severe accident and emergency roadblock!",
        "Dengue epidemic and severe mosquito breeding next to {loc} hospital!",
        "Drainage blocked near {loc} Primary School, deep water on road and children cannot reach safely.",
        "Short circuit and electric shock hazard on wet street near {loc}!",
    ],
    "High": [
        "Complete water supply outage at {loc} {dur}, residents suffering badly.",
        "Large deep potholes near {loc} causing daily two-wheeler accidents and traffic jams.",
        "Streetlights completely dead at {loc} {dur}, unsafe for women and elderly at night.",
        "Old age pension delayed {dur} at {loc}, senior citizen struggling for medicines.",
        "Blocked drainage and foul sewage smell near {loc} {dur}, urgent cleaning needed.",
        "Huge garbage pile rotting outside {loc} {dur}, severe sanitation issue.",
        "Frequent power cuts {dur} at {loc} disrupting hospital and home supply.",
        "Ration card grain supply denied at {loc} {dur}, urgent intervention required.",
    ],
    "Medium": [
        "Road footpath tiles damaged near {loc}, causing inconvenience to pedestrians.",
        "Street sweeping has been irregular at {loc} {dur}, please schedule sanitation staff.",
        "One streetlight pole flickering near {loc}, kindly repair when possible.",
        "Property tax bill mismatch for house near {loc}, requesting correction.",
        "Water pressure is low in the evening at {loc} {dur}.",
        "Trade license renewal pending at {loc} office {dur}.",
        "Speed breaker paint faded near {loc}, needs repainting for visibility.",
        "Park gate hinge broken at {loc}, please assign maintenance.",
    ],
    "Low": [
        "Kindly consider installing extra benches in the public park near {loc}.",
        "Suggestion to plant more shade trees along the walkway at {loc}.",
        "Request to update the signboard spelling outside {loc}.",
        "Routine feedback: please repaint the community center boundary wall at {loc}.",
        "Thank you for recent repairs; kindly add a small dustbin near {loc}.",
        "General inquiry regarding library opening timings at {loc}.",
        "Suggestion to add bicycle parking stands near {loc} park.",
        "Routine request for pruning overgrown tree branches near {loc}.",
    ],
}

FAKE_SPAM_SAMPLES = [
    "asdfghjkl qwertyuiop zxcvbnm test fake complaint",
    "aaaaaaaaaaa bbbbbbbbbbb testing dummy 123456",
    "click here to win free money lottery promo code http://spam-win.xyz",
    "buy now cheap crypto casino subscribe whatsapp me www.promo.example",
    "test test test dummy entry ignore lololol lmao",
    "xkcd qwrtyp sdfghjkl mnbvcxz jklfdsa",
    "FREE MONEY CLICK HERE HTTPS://SCAM-SITE.COM WIN PRIZE NOW!!!",
    "hahahahahaha just testing the portal blah blah blah",
    "qqqqqqqq wwwwwwww eeeeeeee rrrrrrrr tttttttt",
    "promo code discount offer buy followers cheap click link",
    "dummy complaint for testing abc123 xyz789",
    "zzzzzz xxxxxx cccccc vvvvvv fake report lol",
    "earn 50000 daily from home whatsapp me http://earn-fast.biz",
    "hello test 123 checking if this works asdf",
    "skdjfhskdjfh skdjfhskdjfh weiruoweiruoweiru",
    "casino bonus free spins register now www.luckyspin.net",
    "lol lol lol fake complaint nothing happened here",
    "11111111 22222222 33333333 testing bot submission",
    "visit https://cheap-deals.shop for 90 percent off today",
    "mnbvcxz lkjhgfdsa poiuytrewq asdfg",
]


def _build_datasets(seed: int = 42):
    rng = random.Random(seed)

    # 1. Department dataset (7 classes x 80 = 560 samples)
    dept_X, dept_y = [], []
    for dept, templates in DEPT_TEMPLATES.items():
        for i in range(80):
            tmpl = templates[i % len(templates)]
            loc = rng.choice(LOCATIONS)
            dur = rng.choice(DURATIONS)
            text = tmpl.format(loc=loc, dur=dur)
            # Add slight natural phrasing variation
            prefix = rng.choice(["", "Urgent: ", "Complaint regarding ", "Please fix: ", "Civic issue - "])
            dept_X.append(prefix + text)
            dept_y.append(dept)

    # 2. Priority dataset (4 classes x 80 = 320 samples)
    prio_X, prio_y = [], []
    for prio, templates in PRIORITY_TEMPLATES.items():
        for i in range(80):
            tmpl = templates[i % len(templates)]
            loc = rng.choice(LOCATIONS)
            dur = rng.choice(DURATIONS)
            prio_X.append(tmpl.format(loc=loc, dur=dur))
            prio_y.append(prio)

    # 3. Fake/Spam text dataset (220 genuine vs 220 fake/spam)
    genuine_samples = rng.sample(dept_X, 220)
    fake_samples = []
    for i in range(220):
        base = FAKE_SPAM_SAMPLES[i % len(FAKE_SPAM_SAMPLES)]
        if i % 3 == 0:
            # Generate synthetic keyboard mash / repetition
            mash = "".join(rng.choices("bcdfghjklmnpqrstvwxz123", k=rng.randint(14, 28)))
            fake_samples.append(f"{base} {mash}")
        elif i % 3 == 1:
            fake_samples.append(base.upper() + " " + rng.choice(["!!!", "test123", "http://fake.link"]))
        else:
            fake_samples.append(base)

    fake_X = genuine_samples + fake_samples
    fake_y = [0] * len(genuine_samples) + [1] * len(fake_samples)  # 0 = Genuine, 1 = Fake/Spam

    return (dept_X, dept_y), (prio_X, prio_y), (fake_X, fake_y)


def train_and_save_all(verbose: bool = True) -> dict:
    os.makedirs(MODELS_DIR, exist_ok=True)
    (dept_X, dept_y), (prio_X, prio_y), (fake_X, fake_y) = _build_datasets()
    metrics = {}

    # 1. Department Classifier
    X_tr, X_te, y_tr, y_te = train_test_split(dept_X, dept_y, test_size=0.2, random_state=42, stratify=dept_y)
    dept_pipe = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")),
        ("clf", LogisticRegression(C=3.0, max_iter=1000)),
    ])
    dept_pipe.fit(X_tr, y_tr)
    y_pred = dept_pipe.predict(X_te)
    metrics["department_classifier"] = {
        "algorithm": "TF-IDF (1-2 word n-grams) + Multinomial Logistic Regression",
        "classes": len(set(dept_y)),
        "train_samples": len(X_tr),
        "test_samples": len(X_te),
        "accuracy": round(float(accuracy_score(y_te, y_pred)) * 100, 2),
        "macro_f1": round(float(f1_score(y_te, y_pred, average="macro")) * 100, 2),
        "precision": round(float(precision_score(y_te, y_pred, average="macro")) * 100, 2),
        "recall": round(float(recall_score(y_te, y_pred, average="macro")) * 100, 2),
    }
    # Refit on full dataset for production inference
    dept_pipe.fit(dept_X, dept_y)
    joblib.dump(dept_pipe, DEPT_MODEL_PATH)

    # 2. Priority / Urgency Classifier
    X_tr, X_te, y_tr, y_te = train_test_split(prio_X, prio_y, test_size=0.2, random_state=42, stratify=prio_y)
    prio_pipe = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
        ("clf", LogisticRegression(C=2.5, max_iter=1000)),
    ])
    prio_pipe.fit(X_tr, y_tr)
    y_pred = prio_pipe.predict(X_te)
    metrics["priority_classifier"] = {
        "algorithm": "TF-IDF (1-2 word n-grams) + Multinomial Logistic Regression",
        "classes": 4,
        "train_samples": len(X_tr),
        "test_samples": len(X_te),
        "accuracy": round(float(accuracy_score(y_te, y_pred)) * 100, 2),
        "macro_f1": round(float(f1_score(y_te, y_pred, average="macro")) * 100, 2),
        "precision": round(float(precision_score(y_te, y_pred, average="macro")) * 100, 2),
        "recall": round(float(recall_score(y_te, y_pred, average="macro")) * 100, 2),
    }
    prio_pipe.fit(prio_X, prio_y)
    joblib.dump(prio_pipe, PRIORITY_MODEL_PATH)

    # 3. Fake / Spam Text Classifier
    X_tr, X_te, y_tr, y_te = train_test_split(fake_X, fake_y, test_size=0.2, random_state=42, stratify=fake_y)
    fake_pipe = Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=4000, sublinear_tf=True)),
        ("clf", LogisticRegression(C=2.0, max_iter=1000)),
    ])
    fake_pipe.fit(X_tr, y_tr)
    y_pred = fake_pipe.predict(X_te)
    metrics["fake_text_classifier"] = {
        "algorithm": "Char-Level TF-IDF (2-4 char n-grams) + Logistic Regression",
        "classes": 2,
        "train_samples": len(X_tr),
        "test_samples": len(X_te),
        "accuracy": round(float(accuracy_score(y_te, y_pred)) * 100, 2),
        "macro_f1": round(float(f1_score(y_te, y_pred, average="macro")) * 100, 2),
        "precision": round(float(precision_score(y_te, y_pred, average="macro")) * 100, 2),
        "recall": round(float(recall_score(y_te, y_pred, average="macro")) * 100, 2),
    }
    fake_pipe.fit(fake_X, fake_y)
    joblib.dump(fake_pipe, FAKE_MODEL_PATH)

    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)

    if verbose:
        print("Trained & saved 3 Scikit-learn models successfully:")
        for name, m in metrics.items():
            print(f"  - {name}: Accuracy={m['accuracy']}% | Macro F1={m['macro_f1']}% ({m['algorithm']})")
    return metrics


def ensure_models_trained():
    if not (os.path.exists(DEPT_MODEL_PATH) and os.path.exists(PRIORITY_MODEL_PATH) and os.path.exists(FAKE_MODEL_PATH)):
        train_and_save_all(verbose=False)


def load_model_metrics() -> dict:
    ensure_models_trained()
    if os.path.exists(METRICS_PATH):
        with open(METRICS_PATH, "r") as f:
            return json.load(f)
    return {}


if __name__ == "__main__":
    train_and_save_all(verbose=True)
