import os
import uuid
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
import boto3
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError
from triage_engine import analyze_patient

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "careconnect-dev-secret-key")

# AWS Configuration
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
DYNAMODB_TABLE = os.getenv("DYNAMODB_TABLE", "CareConnectPatients")
SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "")  # Set your SNS Topic ARN here or in .env

# Toggle AWS mode automatically (falls back to in-memory list for local testing)
USE_AWS = os.getenv("USE_AWS", "false").lower() == "true"

dynamodb_table = None
sns_client = None

if USE_AWS:
    try:
        dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
        dynamodb_table = dynamodb.Table(DYNAMODB_TABLE)
        sns_client = boto3.client("sns", region_name=AWS_REGION)
        print(f"[AWS] Connected to DynamoDB table '{DYNAMODB_TABLE}' in {AWS_REGION}")
    except (BotoCoreError, ClientError, NoCredentialsError) as e:
        print(f"[AWS Warning] Falling back to local in-memory mode: {e}")
        USE_AWS = False

# In-memory store for local demo without AWS credentials
LOCAL_PATIENTS = [
    {
        "patient_id": "DEMO-101",
        "name": "Ramesh Kumar",
        "age": "58",
        "gender": "Male",
        "contact": "+91 98480 12345",
        "heart_rate": 118,
        "bp": "155/95",
        "spo2": 91,
        "temperature": 98.8,
        "symptoms": "Severe chest pain radiating to left arm, sweating, shortness of breath",
        "priority": "Critical",
        "severity_score": 9,
        "department": "Cardiology",
        "ai_summary": "Critical symptom keywords detected; Low SpO2 (91%)",
        "alert_sent": True,
        "status": "Waiting",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
    },
    {
        "patient_id": "DEMO-102",
        "name": "Lakshmi Devi",
        "age": "34",
        "gender": "Female",
        "contact": "+91 98480 54321",
        "heart_rate": 96,
        "bp": "122/80",
        "spo2": 97,
        "temperature": 101.8,
        "symptoms": "High fever since morning with body pains and dizziness",
        "priority": "Urgent",
        "severity_score": 6,
        "department": "General Medicine / Trauma",
        "ai_summary": "Urgent symptom keywords detected; High Fever (101.8°F)",
        "alert_sent": False,
        "status": "Waiting",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
    },
]


def parse_int(val):
    try:
        return int(val) if val and str(val).strip() != "" else None
    except ValueError:
        return None


def parse_float(val):
    try:
        return float(val) if val and str(val).strip() != "" else None
    except ValueError:
        return None


def send_sns_alert(record):
    if not (USE_AWS and sns_client and SNS_TOPIC_ARN):
        print(f"[LOCAL ALERT SIMULATION] Critical patient: {record['name']} ({record['department']})")
        return True
    try:
        message = (
            f"EMERGENCY TRIAGE ALERT - CareConnect AI\n"
            f"Patient ID: {record['patient_id']}\n"
            f"Name: {record['name']} (Age: {record['age']}, {record['gender']})\n"
            f"Contact: {record['contact']}\n"
            f"Department: {record['department']}\n"
            f"Severity Score: {record['severity_score']}/10\n"
            f"Symptoms: {record['symptoms']}\n"
            f"AI Assessment: {record['ai_summary']}"
        )
        sns_client.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=f"CRITICAL PATIENT: {record['name']} ({record['department']})",
            Message=message,
        )
        return True
    except Exception as e:
        print(f"[SNS Error] Failed to send alert: {e}")
        return False


def get_all_patients():
    if USE_AWS and dynamodb_table:
        try:
            response = dynamodb_table.scan()
            items = response.get("Items", [])
        except Exception as e:
            print(f"[DynamoDB Error] {e}")
            items = LOCAL_PATIENTS
    else:
        items = list(LOCAL_PATIENTS)

    items.sort(key=lambda x: int(x.get("severity_score", 0)), reverse=True)
    return items


@app.route("/")
def index():
    patients = get_all_patients()
    stats = {
        "total": len(patients),
        "critical": sum(1 for p in patients if p.get("priority") == "Critical"),
        "urgent": sum(1 for p in patients if p.get("priority") == "Urgent"),
        "normal": sum(1 for p in patients if p.get("priority") == "Normal"),
    }
    return render_template("index.html", stats=stats, aws_mode=USE_AWS)


@app.route("/triage", methods=["GET", "POST"])
def triage():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        age = request.form.get("age", "").strip()
        gender = request.form.get("gender", "Other")
        contact = request.form.get("contact", "").strip()
        heart_rate = parse_int(request.form.get("heart_rate"))
        bp = request.form.get("bp", "N/A").strip() or "N/A"
        spo2 = parse_int(request.form.get("spo2"))
        temperature = parse_float(request.form.get("temperature"))
        symptoms = request.form.get("symptoms", "").strip()

        analysis = analyze_patient(symptoms, heart_rate, spo2, temperature)
        patient_id = "CC-" + str(uuid.uuid4())[:6].upper()

        record = {
            "patient_id": patient_id,
            "name": name,
            "age": age,
            "gender": gender,
            "contact": contact,
            "heart_rate": heart_rate if heart_rate is not None else "N/A",
            "bp": bp,
            "spo2": spo2 if spo2 is not None else "N/A",
            "temperature": temperature if temperature is not None else "N/A",
            "symptoms": symptoms,
            "priority": analysis["priority"],
            "severity_score": analysis["severity_score"],
            "department": analysis["department"],
            "ai_summary": analysis["ai_summary"],
            "alert_sent": False,
            "status": "Waiting",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }

        if record["priority"] == "Critical":
            record["alert_sent"] = send_sns_alert(record)

        if USE_AWS and dynamodb_table:
            try:
                dynamodb_table.put_item(Item=record)
            except Exception as e:
                print(f"[DynamoDB Save Error] {e}")
                LOCAL_PATIENTS.append(record)
        else:
            LOCAL_PATIENTS.append(record)

        if record["priority"] == "Critical":
            flash(f"CRITICAL ALERT sent for {name} (Score: {record['severity_score']}/10 → {record['department']})", "danger")
        elif record["priority"] == "Urgent":
            flash(f"Patient {name} queued as URGENT ({record['department']}).", "warning")
        else:
            flash(f"Patient {name} queued under Normal OPD.", "success")

        return redirect(url_for("dashboard"))

    return render_template("triage.html", aws_mode=USE_AWS)


@app.route("/dashboard")
def dashboard():
    patients = get_all_patients()
    stats = {
        "total": len(patients),
        "critical": sum(1 for p in patients if p.get("priority") == "Critical"),
        "urgent": sum(1 for p in patients if p.get("priority") == "Urgent"),
        "normal": sum(1 for p in patients if p.get("priority") == "Normal"),
    }
    return render_template("dashboard.html", patients=patients, stats=stats, aws_mode=USE_AWS)


@app.route("/update_status/<patient_id>/<new_status>", methods=["POST"])
def update_status(patient_id, new_status):
    if new_status not in ("Waiting", "In Progress", "Treated"):
        return redirect(url_for("dashboard"))

    if USE_AWS and dynamodb_table:
        try:
            dynamodb_table.update_item(
                Key={"patient_id": patient_id},
                UpdateExpression="SET #s = :val",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":val": new_status},
            )
        except Exception as e:
            print(f"[DynamoDB Update Error] {e}")
    else:
        for p in LOCAL_PATIENTS:
            if p["patient_id"] == patient_id:
                p["status"] = new_status
                break

    flash(f"Updated status for {patient_id} to {new_status}.", "info")
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
