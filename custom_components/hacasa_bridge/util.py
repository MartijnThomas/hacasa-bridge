"""Strict, local-only source validation."""

import math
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


def concentration(value):
    if value is None or isinstance(value, bool):
        raise BridgeError("Missing concentration")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as err:
        raise BridgeError("Invalid concentration") from err
    if not math.isfinite(result) or result < 0:
        raise BridgeError("Invalid concentration")
    return result
