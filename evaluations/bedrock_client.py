
import boto3
from botocore.config import Config


def create_bedrock_client(
    profile_name="hotel-ai-dev",
    region_name="ap-southeast-2",
):
    """Create a Bedrock client with controlled SDK retries."""

    session = boto3.Session(
        profile_name=profile_name,
        region_name=region_name,
    )

    return session.client(
        "bedrock-runtime",
        config=Config(
            retries={
                "mode": "standard",
                "total_max_attempts": 1,
            },
            connect_timeout=10,
            read_timeout=60,
        ),
    )
