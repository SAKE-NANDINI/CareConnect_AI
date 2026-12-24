import os
from decimal import Decimal
import boto3
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError

AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
DYNAMODB_TABLE = os.getenv("DYNAMODB_TABLE", "CareConnectPatients")
SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "")
USE_AWS = os.getenv("USE_AWS", "false").lower() == "true"

dynamodb_table = None
sns_client = None

if USE_AWS:
    try:
        dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
        dynamodb_table = dynamodb.Table(DYNAMODB_TABLE)
        sns_client = boto3.client("sns", region_name=AWS_REGION)
        print(f"[AWS] Connected to DynamoDB table: {DYNAMODB_TABLE}")
    except (BotoCoreError, ClientError, NoCredentialsError) as e:
        print(f"[AWS Init Error] {e}")
        dynamodb_table = None
        sns_client = None


def to_dynamodb_safe(value):
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: to_dynamodb_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [to_dynamodb_safe(v) for v in value]
    return value


def save_patient_record(patient_record: dict):
    item = to_dynamodb_safe(patient_record)
    if dynamodb_table is not None:
        dynamodb_table.put_item(Item=item)
        print(f"[DynamoDB] Saved patient_id: {item.get('patient_id')}")
    else:
        print("[Local Fallback] DynamoDB table not connected")