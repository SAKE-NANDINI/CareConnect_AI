import os
import uuid
from datetime import datetime, timezone
from flask import Flask, render_template, request, redirect, url_for

from aws_store import (
    USE_AWS,
    save_patient_record,
    publish_emergency_alert,
    dynamodb_table,
)

app = Flask(__name__)
LOCAL_PATIENTS = []


def evaluate_triage(hr: int, spo2: int, temp: float, bp: str, symptoms: str):
    score = 2
    reasons = []
    text = (symptoms or "").lower()

    critical_keywords = ["chest pain", "breathlessness", "dizziness", "unconscious", "stroke", "bleeding"]
    if any(k in text for k in critical_keywords):
        score += 4
        reasons.append("Critical symptom keywords detected")

    if hr >= 120 or hr <= 45:
        score += 2
        reasons.append(f"Abnormal Heart Rate ({hr} BPM)")

    if spo2 < 92:
        score += 3
        reasons.append(f"Dangerously low SpO2 ({spo2}%)")

    if temp >= 103.0 or temp <= 95.0:
        score += 1
        reasons.append(f"Abnormal temperature ({temp})")

    score = min(score, 10)
    priority = "Critical" if score >= 7 else ("Moderate" if score >= 4 else "Low")
    department = "Cardiology" if ("chest" in text or hr >= 120 or spo2 < 92) else "General Medicine"
    assessment = "; ".join(reasons) if reasons else "Vitals within acceptable range"
    return score, priority, department, assessment


def load_all_patients():
    if USE_AWS and dynamodb_table is not None:
        try:
            resp = dynamodb_table.scan()
            items = resp.get("Items", [])
            items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            return items
        except Exception as e:
            print(f"[DynamoDB Scan Error] {e}")
    return list(reversed(LOCAL_PATIENTS))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/triage", methods=["GET", "POST"])
def triage():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        age = int(request.form.get("age", "0") or 0)
        gender = request.form.get("gender", "").strip()
        contact = request.form.get("contact", "").strip()
        hr = int(request.form.get("heart_rate", "0") or 0)
        bp = request.form.get("bp", "").strip()
        spo2 = int(request.form.get("spo2", "0") or 0)
        temp = float(request.form.get("temperature", "98.6") or 98.6)
        symptoms = request.form.get("symptoms", "").strip()

        score, priority, department, assessment = evaluate_triage(hr, spo2, temp, bp, symptoms)
        patient_id = f"CC-{uuid.uuid4().hex[:6].upper()}"

        record = {
            "patient_id": patient_id,
            "name": name,
            "age": age,
            "gender": gender,
            "contact": contact,
            "heart_rate": hr,
            "bp": bp,
            "spo2": spo2,
            "temperature": temp,
            "symptoms": symptoms,
            "severity_score": score,
            "priority": priority,
            "department": department,
            "ai_assessment": assessment,
            "status": "Pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        LOCAL_PATIENTS.append(record)

        try:
            save_patient_record(record)
        except Exception as e:
            print(f"[DynamoDB Save Error] {e}")

        if priority == "Critical":
            try:
                sent = publish_emergency_alert(record)
                if sent:
                    record["status"] = "SNS Sent"
            except Exception as e:
                print(f"[SNS Error] {e}")

        return redirect(url_for("dashboard"))

    return render_template("triage.html")


@app.route("/dashboard")
def dashboard():
    patients = load_all_patients()
    return render_template("dashboard.html", patients=patients)


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)