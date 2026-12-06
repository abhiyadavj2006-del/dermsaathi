"""DermSaathi backend (Flask) for Vercel.

Serves the static demo page and the two demo API routes:
  POST /api/triage   -> rule-based urgency (green/amber/red) + reasons
  GET  /api/clinics  -> small illustrative list of Lucknow-area PHCs/CHC

The scoring rules below were recovered from the original CLI deployment's
live API (Nov 27 2026) by probing it, so the rebuilt backend answers
exactly like the original: same points, same thresholds, same wording.
Guidance only - not a diagnosis.
"""

import os

from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

POINTS = {
    "who": {"adult": 0, "child": 10, "elderly": 10, "pregnant": 10},
    "pain_itching": {"none": 0, "mild": 5, "moderate": 10, "severe": 20},
    "spreading": {"no": 0, "slowly": 10, "fast": 30},
    "fever": {"no": 0, "mild": 10, "high": 30},
    "duration": {
        "less_than_3_days": 0,
        "3_to_14_days": 5,
        "more_than_2_weeks": 10,
        "more_than_month": 15,
    },
}

# (question, value) -> (English reason, Hindi reason). Order follows the form.
REASONS = {
    ("who", "child"): (
        "A child is affected \u2014 earlier care is safer",
        "Bachcha prabhavit hai \u2014 jaldi dekhbhal behtar hai",
    ),
    ("who", "elderly"): (
        "An elderly person is affected \u2014 earlier care is safer",
        "Buzurg vyakti prabhavit hai \u2014 jaldi dekhbhal behtar hai",
    ),
    ("who", "pregnant"): (
        "A pregnant woman is affected \u2014 earlier care is safer",
        "Garbhvati mahila prabhavit hai \u2014 jaldi dekhbhal behtar hai",
    ),
    ("duration", "3_to_14_days"): (
        "Problem has lasted 3-14 days",
        "Samashya 3-14 din se hai",
    ),
    ("duration", "more_than_2_weeks"): (
        "Problem has lasted more than 2 weeks",
        "Samashya 2 hafte se zyada se hai",
    ),
    ("duration", "more_than_month"): (
        "Problem has lasted more than a month",
        "Samashya ek mahine se zyada se hai",
    ),
    ("pain_itching", "mild"): ("Mild pain or itching", "Halka dard ya khujli"),
    ("pain_itching", "moderate"): (
        "Moderate pain or itching",
        "Madhyam dard ya khujli",
    ),
    ("pain_itching", "severe"): (
        "Severe pain or itching \u2014 a red-flag symptom",
        "Tez dard ya khujli \u2014 ek chetavni wala lakshan",
    ),
    ("spreading", "slowly"): ("Spreading slowly", "Dheere-dheere phail raha hai"),
    ("spreading", "fast"): (
        "Spreading fast \u2014 a red-flag symptom",
        "Tezi se phail raha hai \u2014 ek chetavni wala lakshan",
    ),
    ("fever", "mild"): ("Mild fever", "Halka bukhaar"),
    ("fever", "high"): (
        "High fever \u2014 a red-flag symptom",
        "Tez bukhaar \u2014 ek chetavni wala lakshan",
    ),
}

NEXT_STEPS = {
    "green": [
        (
            "Keep the area clean and dry; avoid scratching.",
            "Jagah ko saaf aur sookha rakhen; khujlayen nahi.",
        ),
        (
            "Use a simple moisturiser; avoid harsh home remedies and steroid creams unless a doctor advises them.",
            "Saada moisturiser lagayen; doctor ki salah ke bina tez gharelu nuskhe ya steroid cream na lagayen.",
        ),
        (
            "Watch for 3 days \u2014 if it spreads, pain increases, or fever appears, check again or see a doctor.",
            "3 din tak nazar rakhen \u2014 agar phailne lage, dard badhe ya bukhaar aaye to dobara check karen ya doctor se milen.",
        ),
    ],
    "amber": [
        (
            "See a dermatologist or the nearest PHC within the next 2-3 days.",
            "Agale 2-3 din me dermatologist ya nazdeeki PHC se milen.",
        ),
        (
            "Do not scratch; keep the area clean and covered if it irritates.",
            "Khujlayen nahi; jagah ko saaf rakhen, pareshani ho to dhak kar rakhen.",
        ),
        (
            "Do not start steroid or antibiotic creams on your own.",
            "Apni marzi se steroid ya antibiotic cream shuru na karen.",
        ),
        (
            "Take this result with you \u2014 it is guidance, not a diagnosis.",
            "Yeh result saath le jayen \u2014 yeh margdarshan hai, nidaan nahi.",
        ),
    ],
    "red": [
        (
            "See a dermatologist promptly \u2014 today if possible.",
            "Jald se jald dermatologist se milen \u2014 aaj hi, agar ho sake.",
        ),
        (
            "If pain is severe or fever is high, go to the nearest PHC or hospital now.",
            "Agar dard tez hai ya bukhaar zyada hai to abhi nazdeeki PHC ya hospital jayen.",
        ),
        (
            "This case is flagged for human dermatologist review.",
            "Yeh case manav dermatologist ki sameeksha ke liye chihnit hai.",
        ),
        (
            "Do not wait for home remedies to work.",
            "Gharelu nuskhon ke asar ka intezar na karen.",
        ),
    ],
}

DISCLAIMER_EN = (
    "DermSaathi gives guidance only \u2014 it is not a diagnosis and not a "
    "substitute for a doctor. If you are worried, see a dermatologist."
)
DISCLAIMER_HI = (
    "DermSaathi sirf margdarshan deta hai \u2014 yeh nidaan (diagnosis) nahi hai "
    "aur doctor ki jagah nahi le sakta. Agar chinta hai to dermatologist se milen."
)

CLINICS = [
    {"area": "Bakshi Ka Talab", "demo": True, "distance_km": 18, "name": "Primary Health Centre, Bakshi Ka Talab", "phone": None, "timings": "09:00-16:00 (typical \u2014 verify before visiting)", "type": "Government PHC"},
    {"area": "Malihabad", "demo": True, "distance_km": 27, "name": "Primary Health Centre, Malihabad", "phone": None, "timings": "09:00-16:00 (typical \u2014 verify before visiting)", "type": "Government PHC"},
    {"area": "Mohanlalganj", "demo": True, "distance_km": 21, "name": "Primary Health Centre, Mohanlalganj", "phone": None, "timings": "09:00-16:00 (typical \u2014 verify before visiting)", "type": "Government PHC"},
    {"area": "Gosainganj", "demo": True, "distance_km": 20, "name": "Primary Health Centre, Gosainganj", "phone": None, "timings": "09:00-16:00 (typical \u2014 verify before visiting)", "type": "Government PHC"},
    {"area": "Chinhat", "demo": True, "distance_km": 12, "name": "Primary Health Centre, Chinhat", "phone": None, "timings": "09:00-16:00 (typical \u2014 verify before visiting)", "type": "Government PHC"},
    {"area": "Kakori", "demo": True, "distance_km": 15, "name": "Primary Health Centre, Kakori", "phone": None, "timings": "09:00-16:00 (typical \u2014 verify before visiting)", "type": "Government PHC"},
    {"area": "Itaunja", "demo": True, "distance_km": 24, "name": "Primary Health Centre, Itaunja", "phone": None, "timings": "09:00-16:00 (typical \u2014 verify before visiting)", "type": "Government PHC"},
    {"area": "Sarojini Nagar", "demo": True, "distance_km": 10, "name": "Community Health Centre, Sarojini Nagar", "phone": None, "timings": "09:00-16:00 (typical \u2014 verify before visiting)", "type": "Government CHC"},
]

CLINICS_NOTE_EN = (
    "DEMO / SAMPLE DATA for the DermSaathi Brandstorm prototype only. These entries are a small illustrative list of the kind of government primary health centres that exist around Lucknow \u2014 names, timings and distances are NOT verified facts. Do NOT use this list to find real care; verify before visiting any clinic."
)
CLINICS_NOTE_HI = (
    "DEMO / NAMUNA DATA \u2014 sirf DermSaathi Brandstorm prototype ke liye. Yeh Lucknow ke aas-paas ke sarkari swasthya kendron ke prakar ki ek chhoti si udaharan-soochi hai \u2014 naam, samay aur doori ki pushti NAHI hui hai. Asli ilaaj ke liye is soochi par bharosa na karen; jaane se pehle jaanch kar len."
)

MAX_SCORE = 105


@app.route("/")
def home():
    return send_from_directory(ROOT, "index.html")


@app.route("/api/triage", methods=["POST"])
def triage():
    data = request.get_json(force=True, silent=True) or {}
    breakdown = {}
    reasons = []
    for question in ("who", "duration", "pain_itching", "spreading", "fever"):
        value = data.get(question)
        pts = POINTS.get(question, {}).get(value, 0)
        breakdown[question] = pts
        if pts:
            en, hi = REASONS.get((question, value), ("", ""))
            reasons.append({"en": en, "hi": hi, "points": pts})
    score = sum(breakdown.values())
    if score < 20:
        urgency = "green"
    elif score < 40:
        urgency = "amber"
    else:
        urgency = "red"
    return jsonify(
        {
            "breakdown": breakdown,
            "disclaimer_en": DISCLAIMER_EN,
            "disclaimer_hi": DISCLAIMER_HI,
            "flagged_for_review": urgency == "red",
            "max_score": MAX_SCORE,
            "needs_doctor": urgency != "green",
            "next_steps": [
                {"en": en, "hi": hi} for en, hi in NEXT_STEPS[urgency]
            ],
            "photo_provided": bool(data.get("photo_provided")),
            "reasons": reasons,
            "score": score,
            "urgency": urgency,
        }
    )


@app.route("/api/clinics")
def clinics():
    return jsonify(
        {
            "clinics": CLINICS,
            "demo_data": True,
            "district": "Lucknow, Uttar Pradesh (sample)",
            "note_en": CLINICS_NOTE_EN,
            "note_hi": CLINICS_NOTE_HI,
        }
    )
