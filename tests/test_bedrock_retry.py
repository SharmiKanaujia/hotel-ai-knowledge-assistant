
from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import ClientError

from evaluations.bedrock_retry import call_with_retry


def make_aws_error(code):
    return ClientError(
        error_response={
            "Error": {
                "Code": code,
                "Message": "Simulated AWS error",
            }
        },
        operation_name="Converse",
    )


def test_success_first_attempt():
    operation = Mock(return_value="success")

    result = call_with_retry(
        operation,
        max_attempts=3,
        base_delay=0,
    )

    assert result == "success"
    assert operation.call_count == 1


@patch("evaluations.bedrock_retry.time.sleep")
def test_retry_after_throttling(mock_sleep):
    operation = Mock(side_effect=[
        make_aws_error("ThrottlingException"),
        "success",
    ])

    result = call_with_retry(
        operation,
        max_attempts=3,
        base_delay=1,
    )

    assert result == "success"
    assert operation.call_count == 2
    mock_sleep.assert_called_once_with(1)


@patch("evaluations.bedrock_retry.time.sleep")
def test_exponential_backoff(mock_sleep):
    operation = Mock(side_effect=[
        make_aws_error("ThrottlingException"),
        make_aws_error("ServiceUnavailableException"),
        "success",
    ])

    result = call_with_retry(
        operation,
        max_attempts=3,
        base_delay=1,
    )

    assert result == "success"
    assert operation.call_count == 3
    assert [
        call.args[0] for call in mock_sleep.call_args_list
    ] == [1, 2]


@patch("evaluations.bedrock_retry.time.sleep")
def test_non_retryable_error(mock_sleep):
    operation = Mock(
        side_effect=make_aws_error("ValidationException")
    )

    with pytest.raises(ClientError):
        call_with_retry(
            operation,
            max_attempts=3,
        )

    assert operation.call_count == 1
    mock_sleep.assert_not_called()


@patch("evaluations.bedrock_retry.time.sleep")
def test_retry_exhaustion(mock_sleep):
    operation = Mock(
        side_effect=make_aws_error("ThrottlingException")
    )

    with pytest.raises(ClientError):
        call_with_retry(
            operation,
            max_attempts=3,
            base_delay=1,
        )

    assert operation.call_count == 3
    assert mock_sleep.call_count == 2


@pytest.mark.parametrize(
    "attempts",
    [0, -1, 1.5, True],
)
def test_invalid_attempts(attempts):
    with pytest.raises(ValueError):
        call_with_retry(
            lambda: "success",
            max_attempts=attempts,
        )


def test_negative_delay():
    with pytest.raises(ValueError):
        call_with_retry(
            lambda: "success",
            base_delay=-1,
        )
