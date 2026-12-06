
from unittest.mock import patch

from evaluations.bedrock_client import create_bedrock_client


@patch("evaluations.bedrock_client.boto3.Session")
def test_bedrock_client_configuration(mock_session):
    client = create_bedrock_client(
        profile_name="test-profile",
        region_name="ap-southeast-2",
    )

    mock_session.assert_called_once_with(
        profile_name="test-profile",
        region_name="ap-southeast-2",
    )

    mock_client = mock_session.return_value.client

    mock_client.assert_called_once()

    args, kwargs = mock_client.call_args

    assert args[0] == "bedrock-runtime"

    config = kwargs["config"]

    assert config.retries == {
        "mode": "standard",
        "total_max_attempts": 1,
    }

    assert config.connect_timeout == 10
    assert config.read_timeout == 60

    assert client is mock_client.return_value
