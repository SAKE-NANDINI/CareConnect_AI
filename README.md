# CareConnect AI – Intelligent Patient Triage & Emergency Alert Platform

An AWS-powered Flask web application that analyzes patient symptoms and vitals, classifies emergency severity (**Critical**, **Urgent**, **Normal**), stores patient records in **Amazon DynamoDB**, and sends real-time **Amazon SNS** alerts to duty doctors for critical cases.

## Tech Stack
- **Backend:** Python, Flask, Boto3
- **Frontend:** HTML5, Bootstrap 5
- **Cloud (AWS):** EC2, DynamoDB, SNS, IAM

## Folder Structure
```
careconnect_ai/
├── app.py                  # Flask server + AWS DynamoDB/SNS integration
├── triage_engine.py        # AI/Rule-based symptom & vitals triage engine
├── requirements.txt        # Python dependencies
├── .gitignore
├── README.md
└── templates/
    ├── index.html          # Landing page
    ├── triage.html         # Patient triage intake form
    └── dashboard.html      # Doctor live priority queue dashboard
```

## 1. Run Locally (Without AWS)
```bash
git clone https://github.com/<your-username>/careconnect-ai.git
cd careconnect-ai
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:5000` in your browser. By default, `USE_AWS=false` so it runs cleanly in local demo mode.

## 2. AWS Setup
1. **DynamoDB:** Create table `CareConnectPatients` with Partition Key `patient_id` (String).
2. **SNS:** Create Standard topic `CareConnectAlerts`, subscribe your Email/Phone, and copy the Topic ARN.
3. **IAM Role:** Create role `CareConnectEC2Role` for EC2 with `AmazonDynamoDBFullAccess` and `AmazonSNSFullAccess`.

## 3. Deploy on AWS EC2 (Ubuntu 24.04)
```bash
sudo apt update && sudo apt install python3-pip git -y
git clone https://github.com/<your-username>/careconnect-ai.git
cd careconnect-ai
pip3 install -r requirements.txt --break-system-packages

export USE_AWS=true
export AWS_REGION=ap-south-1
export DYNAMODB_TABLE=CareConnectPatients
export SNS_TOPIC_ARN=arn:aws:sns:ap-south-1:YOUR_ACCOUNT_ID:CareConnectAlerts

python3 app.py
```
Open `http://<YOUR_EC2_PUBLIC_IP>:5000` (ensure TCP Port `5000` is allowed in the EC2 Security Group).
