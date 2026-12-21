
import os
import boto3

PROFILE = "hotel-ai-dev"
REGION = "ap-southeast-2"
MODEL_ID = os.getenv(
    "BEDROCK_MODEL_ID",
    "amazon.nova-lite-v1:0",
)

session = boto3.Session(
    profile_name=PROFILE,
    region_name=REGION,
)

client = session.client("bedrock-runtime")

print("Testing Bedrock runtime...")
print("Region:", REGION)
print("Model:", MODEL_ID)

response = client.converse(
    modelId=MODEL_ID,
    messages=[
        {
            "role": "user",
            "content": [
                {"text": "Reply with only the word READY."}
            ],
        }
    ],
    inferenceConfig={
        "maxTokens": 16,
        "temperature": 0,
    },
)

print("Stop reason:", response["stopReason"])
print("Answer:", response["output"]["message"]["content"])
print("Token usage:", response.get("usage"))
