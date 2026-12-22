"""
AI Triage Engine for CareConnect AI
Classifies patient symptoms and vitals into priority levels:
Critical (Score 8-10), Urgent (Score 5-7), Normal (Score 1-4).
"""

CRITICAL_KEYWORDS = [
    "chest pain", "heart attack", "cardiac", "shortness of breath", "breathing",
    "unconscious", "stroke", "paralysis", "heavy bleeding", "severe bleed",
    "choking", "seizure", "convulsion", "no pulse", "anaphylaxis", "poison"
]

URGENT_KEYWORDS = [
    "fracture", "broken bone", "high fever", "vomiting", "burn", "dizzy",
    "dizziness", "severe pain", "head injury", "asthma", "wheezing",
    "abdominal pain", "dehydration", "cut", "laceration", "allergic"
]

DEPARTMENT_MAP = {
    "chest": "Cardiology",
    "heart": "Cardiology",
    "breath": "Pulmonology / Emergency",
    "asthma": "Pulmonology",
    "wheezing": "Pulmonology",
    "stroke": "Neurology",
    "seizure": "Neurology",
    "paralysis": "Neurology",
    "head": "Neurology",
    "dizzy": "Neurology / General",
    "fracture": "Orthopedics",
    "broken": "Orthopedics",
    "bone": "Orthopedics",
    "bleed": "Trauma / Surgery",
    "cut": "Trauma / Surgery",
    "burn": "Trauma / Burns",
}


def detect_department(text: str, priority: str) -> str:
    for keyword, dept in DEPARTMENT_MAP.items():
        if keyword in text:
            return dept
    if priority == "Critical":
        return "Emergency / ICU"
    elif priority == "Urgent":
        return "General Medicine / Trauma"
    return "OPD / General"


def analyze_patient(symptoms: str, heart_rate: int = None, spo2: int = None, temperature: float = None):
    text = (symptoms or "").lower()
    score = 2
    priority = "Normal"
    reasons = []

    # Symptom text analysis
    if any(k in text for k in CRITICAL_KEYWORDS):
        score = max(score, 9)
        priority = "Critical"
        reasons.append("Critical symptom keywords detected")
    elif any(k in text for k in URGENT_KEYWORDS):
        score = max(score, 6)
        priority = "Urgent"
        reasons.append("Urgent symptom keywords detected")

    # Vitals check
    if heart_rate is not None:
        if heart_rate >= 120 or heart_rate <= 45:
            score = max(score, 9)
            priority = "Critical"
            reasons.append(f"Abnormal Heart Rate ({heart_rate} BPM)")
        elif heart_rate >= 100 or heart_rate <= 55:
            if priority == "Normal":
                priority = "Urgent"
            score = max(score, 6)
            reasons.append(f"Elevated/Low Heart Rate ({heart_rate} BPM)")

    if spo2 is not None:
        if spo2 < 90:
            score = max(score, 10)
            priority = "Critical"
            reasons.append(f"Dangerously low SpO2 ({spo2}%)")
        elif spo2 < 94:
            if priority == "Normal":
                priority = "Urgent"
            score = max(score, 7)
            reasons.append(f"Low SpO2 ({spo2}%)")

    if temperature is not None:
        if temperature >= 103.5:
            score = max(score, 8)
            priority = "Critical"
            reasons.append(f"Hyperpyrexia / Very High Fever ({temperature}°F)")
        elif temperature >= 101.0:
            if priority == "Normal":
                priority = "Urgent"
            score = max(score, 6)
            reasons.append(f"High Fever ({temperature}°F)")

    department = detect_department(text, priority)
    summary = "; ".join(reasons) if reasons else "Routine symptoms, vitals stable"

    return {
        "priority": priority,
        "severity_score": min(score, 10),
        "department": department,
        "ai_summary": summary,
    }
