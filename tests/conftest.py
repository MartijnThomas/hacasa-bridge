"""Local-only fixtures; no provider integration or external network needed."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hacasa_bridge.const import DOMAIN


@pytest.fixture(autouse=True)
def integrations(enable_custom_integrations):
    yield


@pytest.fixture
def now(freezer):
    instant = datetime(2026, 11, 28, 16, 30, tzinfo=timezone.utc)
    freezer.move_to(instant)
    return instant


@pytest.fixture
def entry(hass):
    result = MockConfigEntry(domain=DOMAIN, title="HaCasa", data={})
    result.add_to_hass(hass)
    return result


@pytest.fixture
def records():
    return AsyncMock()
