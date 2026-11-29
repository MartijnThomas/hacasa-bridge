"""The bridge must appear in Integrations and in the export config-entry picker."""

from homeassistant.components.config.config_entries import (
    _async_matching_config_entries_json_fragments,
)
from homeassistant.loader import async_get_integration

from custom_components.hacasa_bridge.const import DOMAIN


async def test_bridge_is_visible_to_integration_and_export_filters(hass, entry):
    integration = await async_get_integration(hass, DOMAIN)
    assert integration.integration_type == "service"
    entries = await _async_matching_config_entries_json_fragments(
        hass, ["device", "hub", "service"], DOMAIN
    )
    assert len(entries) == 1
    assert not await _async_matching_config_entries_json_fragments(hass, ["helper"], DOMAIN)
