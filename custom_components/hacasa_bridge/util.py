"""Strict, local-only source validation."""

from datetime import datetime, timezone


class BridgeError(Exception):
    """A source cannot be safely interpreted."""


def timestamp(value):
    try:
        result = datetime.fromisoformat(value)
        if result.tzinfo is None:
            raise ValueError("Missing timezone")
        return result.astimezone(timezone.utc)
    except (TypeError, ValueError) as err:
        raise BridgeError("Invalid timestamp") from err
