
import time

from botocore.exceptions import (
    ClientError,
    ConnectionClosedError,
    EndpointConnectionError,
    ReadTimeoutError,
)


RETRYABLE_ERROR_CODES = {
    "ThrottlingException",
    "TooManyRequestsException",
    "ServiceUnavailableException",
    "InternalServerException",
    "ModelTimeoutException",
    "ModelNotReadyException",
}


def call_with_retry(
    operation,
    max_attempts=3,
    base_delay=1.0,
):
    """Retry an AWS operation only for transient failures."""

    if (
        type(max_attempts) is not int
        or max_attempts < 1
    ):
        raise ValueError(
            "max_attempts must be a positive integer."
        )

    if base_delay < 0:
        raise ValueError(
            "base_delay cannot be negative."
        )

    for attempt in range(max_attempts):
        try:
            return operation()

        except ClientError as exc:
            error_code = exc.response.get(
                "Error", {}
            ).get("Code")

            if error_code not in RETRYABLE_ERROR_CODES:
                raise

            error = exc

        except (
            ConnectionClosedError,
            EndpointConnectionError,
            ReadTimeoutError,
        ) as exc:
            error = exc

        if attempt == max_attempts - 1:
            raise error

        delay = base_delay * (2 ** attempt)
        time.sleep(delay)
