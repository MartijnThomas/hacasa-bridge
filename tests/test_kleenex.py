"""Kleenex registry discovery and local provider-level adaptation."""

import json
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.hacasa_bridge import async_setup_entry
from custom_components.hacasa_bridge.const import DOMAIN
from custom_components.hacasa_bridge.kleenex import (
    DEFAULT_NAMES,
    KLEENEX_DOMAIN,
    KLEENEX_NAME,
    enabled_sources,
    kleenex_attributes,
    pollen_display_name,
)
from custom_components.hacasa_bridge.util import BridgeError


def test_short_group_and_species_names():
    assert pollen_display_name("trees", None, DEFAULT_NAMES) == "Trees (total)"
    assert pollen_display_name("grass", None, DEFAULT_NAMES) == "Grasses (total)"
    assert pollen_display_name("weeds", None, DEFAULT_NAMES) == "Weeds (total)"
    assert pollen_display_name("grass", "Poaceae", DEFAULT_NAMES) == "Grasses"
    assert pollen_display_name("trees", "  hazelaar  ", DEFAULT_NAMES) == "Hazelaar"


@pytest.fixture
def kleenex(hass, now):
    source = MockConfigEntry(domain=KLEENEX_DOMAIN, title="Synthetic pollen", data={})
    source.add_to_hass(hass)
    coordinator = SimpleNamespace(
        data={
            "error": "",
            "pollen": [
                {
                    "date": date(2026, 11, 28),
                    "trees_level": "moderate",
                    "trees_details": [{"name": "Synthetic species", "level": "high"}],
                },
                {
                    "date": date(2026, 11, 29),
                    "trees_level": "very-high",
                    "trees_details": [{"name": "Synthetic species", "level": "low"}],
                },
            ],
        },
        last_update_success=True,
        async_add_listener=Mock(return_value=Mock()),
    )
    hass.data[KLEENEX_DOMAIN] = {source.entry_id: coordinator}
    return source, coordinator


def register(hass, source, suffix, disabled=False):
    entity = er.async_get(hass).async_get_or_create(
        "sensor",
        KLEENEX_DOMAIN,
        f"{source.entry_id}-{KLEENEX_NAME}{suffix}",
        config_entry=source,
        disabled_by=er.RegistryEntryDisabler.USER if disabled else None,
    )
    if not disabled:
        hass.states.async_set(entity.entity_id, "moderate")
    return entity


@pytest.mark.parametrize(
    "level,expected", [("low", 1), ("moderate", 2), ("high", 3), ("very-high", 3)]
)
def test_provider_levels(kleenex, level, expected):
    _, coordinator = kleenex
    coordinator.data["pollen"][0]["trees_level"] = level
    result = kleenex_attributes(coordinator, "trees", None, "2026-11-28")
    assert result["level"] == expected
    assert result["state_tomorrow"] == 3


@pytest.mark.parametrize("change", ["error", "failure", "stale", "unknown", "missing", "schema"])
def test_bad_data_is_not_zero(kleenex, change):
    _, coordinator = kleenex
    if change == "error":
        coordinator.data["error"] = "Source error"
    elif change == "failure":
        coordinator.last_update_success = False
    elif change == "stale":
        coordinator.data["pollen"][0]["date"] = "2026-11-27"
    elif change == "unknown":
        coordinator.data["pollen"][0]["trees_level"] = "extreme"
    elif change == "missing":
        coordinator.data = None
    else:
        coordinator.data["pollen"] = {}
    with pytest.raises(BridgeError):
        kleenex_attributes(coordinator, "trees", None, "2026-11-28")


def test_arbitrary_species_and_missing_tomorrow(kleenex):
    _, coordinator = kleenex
    coordinator.data["pollen"] = coordinator.data["pollen"][:1]
    result = kleenex_attributes(coordinator, "trees", "Synthetic species", "2026-11-28")
    assert result["level"] == 3
    assert result["state_tomorrow"] is None
    with pytest.raises(BridgeError):
        kleenex_attributes(coordinator, "trees", "Missing species", "2026-11-28")


def test_discovery_deduplicates_and_ignores_diagnostics(hass, kleenex):
    source, _ = kleenex
    register(hass, source, "trees")
    level = register(hass, source, "trees_level")
    detail = register(hass, source, "trees_details-Synthetic species-value")
    register(hass, source, "trees_details-Disabled-level", disabled=True)
    register(hass, source, "latitude")
    found = enabled_sources(hass, source.entry_id)
    assert set(found) == {"trees", "trees_details-Synthetic species"}
    assert found["trees"][0] == level
    assert found["trees_details-Synthetic species"][0] == detail


async def test_kleenex_flow(hass, kleenex):
    source, _ = kleenex
    with patch("custom_components.hacasa_bridge.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": config_entries.SOURCE_USER},
            data={"kleenex_entry_id": source.entry_id},
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()


async def test_waits_for_kleenex_loading(hass, entry):
    hass.config_entries.async_update_entry(entry, data={"kleenex_entry_id": "not_loaded"})
    with pytest.raises(ConfigEntryNotReady):
        await async_setup_entry(hass, entry)


async def test_source_rename_and_removal(hass, entry, kleenex):
    source, _ = kleenex
    original = register(hass, source, "trees_level")
    hass.config_entries.async_update_entry(entry, data={"kleenex_entry_id": source.entry_id})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    adapter_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_kleenex_{source.entry_id}_trees"
    )
    registry.async_update_entity(original.entity_id, new_entity_id="sensor.renamed_source")
    hass.states.async_set("sensor.renamed_source", "moderate")
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=2))
    await hass.async_block_till_done()
    assert hass.states.get(adapter_id).attributes["source_entity"] == "sensor.renamed_source"
    registry.async_remove("sensor.renamed_source")
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
    await hass.async_block_till_done()
    response = await hass.services.async_call(
        DOMAIN,
        "export_config",
        {"config_entry_id": entry.entry_id},
        blocking=True,
        return_response=True,
    )
    assert json.loads(response["configuration"])["outPollen"] == []
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_setup_export_updates_and_enable_disable(hass, entry, kleenex):
    source, coordinator = kleenex
    summary = register(hass, source, "trees_level")
    detail = register(hass, source, "trees_details-Synthetic species-value")
    ignored = register(hass, source, "weeds_level", disabled=True)
    hass.config_entries.async_update_entry(entry, data={"kleenex_entry_id": source.entry_id})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    adapter_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_kleenex_{source.entry_id}_trees"
    )
    assert hass.states.get(adapter_id).state == "2"
    detail_id = registry.async_get_entity_id(
        "sensor",
        DOMAIN,
        f"{entry.entry_id}_kleenex_{source.entry_id}_trees_details-Synthetic species",
    )
    assert hass.states.get(detail_id).state == "3"
    assert hass.states.get(detail_id).attributes["state_tomorrow"] == 1
    assert "latitude" not in str(hass.states.get(detail_id).attributes)
    coordinator.data["pollen"][0]["trees_level"] = "high"
    coordinator.async_add_listener.call_args_list[0].args[0]()
    await hass.async_block_till_done()
    assert hass.states.get(adapter_id).state == "3"
    registry.async_update_entity(detail_id, new_entity_id="sensor.custom_pollen_name")
    await hass.async_block_till_done()
    response = await hass.services.async_call(
        DOMAIN,
        "export_config",
        {"config_entry_id": entry.entry_id},
        blocking=True,
        return_response=True,
    )
    assert set(json.loads(response["configuration"])["outPollen"]) == {
        adapter_id,
        "sensor.custom_pollen_name",
    }
    registry.async_update_entity(summary.entity_id, disabled_by=er.RegistryEntryDisabler.USER)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=2))
    await hass.async_block_till_done()
    response = await hass.services.async_call(
        DOMAIN,
        "export_config",
        {"config_entry_id": entry.entry_id},
        blocking=True,
        return_response=True,
    )
    assert json.loads(response["configuration"])["outPollen"] == ["sensor.custom_pollen_name"]
    registry.async_update_entity(ignored.entity_id, disabled_by=None)
    hass.states.async_set(ignored.entity_id, "low")
    coordinator.data["pollen"][0]["weeds_level"] = "low"
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
    await hass.async_block_till_done()
    weeds_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_kleenex_{source.entry_id}_weeds"
    )
    assert hass.states.get(weeds_id).state == "1"
    hass.states.async_set(detail.entity_id, "unavailable")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.custom_pollen_name").state == "unavailable"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_all_groups_and_arbitrary_enabled_detail_species_exported(hass, entry, kleenex):
    source, coordinator = kleenex
    expected = set()
    registry = er.async_get(hass)
    for group in ("trees", "grass", "weeds"):
        details = []
        for name in ("Synthetic-A", "Synthetic B"):
            details.append({"name": name, "level": "moderate"})
            register(hass, source, f"{group}_details-{name}-value")
            register(hass, source, f"{group}_details-{name}-level")
        for day in coordinator.data["pollen"]:
            day[f"{group}_details"] = details
    hass.config_entries.async_update_entry(entry, data={"kleenex_entry_id": source.entry_id})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    for group in ("trees", "grass", "weeds"):
        for name in ("Synthetic-A", "Synthetic B"):
            entity_id = registry.async_get_entity_id(
                "sensor",
                DOMAIN,
                f"{entry.entry_id}_kleenex_{source.entry_id}_{group}_details-{name}",
            )
            expected.add(entity_id)
            assert hass.states.get(entity_id).state == "2"
    response = await hass.services.async_call(
        DOMAIN,
        "export_config",
        {"config_entry_id": entry.entry_id},
        blocking=True,
        return_response=True,
    )
    assert set(json.loads(response["configuration"])["outPollen"]) == expected
    assert len(expected) == 6
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.parametrize("custom_name", [None, "Mijn eigen pollennaam"])
async def test_short_dutch_names_preserve_existing_ids_and_custom_names(
    hass, entry, kleenex, custom_name
):
    source, coordinator = kleenex
    hass.config.language = "nl"
    register(hass, source, "trees_level")
    register(hass, source, "trees_details-Hazelaar-level")
    register(hass, source, "grass_details-Poaceae-level")
    for day in coordinator.data["pollen"]:
        day["trees_details"] = [{"name": "Hazelaar", "level": "low"}]
        day["grass_details"] = [{"name": "Poaceae", "level": "moderate"}]
    registry = er.async_get(hass)
    original = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{entry.entry_id}_kleenex_{source.entry_id}_trees",
        config_entry=entry,
        suggested_object_id="hacasa_bridge_trees_pollen_kleenex",
        original_name="trees pollen (Kleenex)",
        has_entity_name=True,
    )
    if custom_name:
        registry.async_update_entity(original.entity_id, name=custom_name)
    hass.config_entries.async_update_entry(entry, data={"kleenex_entry_id": source.entry_id})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(original.entity_id).attributes["friendly_name"] == (
        custom_name or "Bomen (totaal)"
    )
    assert registry.async_get(original.entity_id).original_name == "Bomen (totaal)"
    for key, expected in [
        ("trees_details-Hazelaar", "Hazelaar"),
        ("grass_details-Poaceae", "Grassen"),
    ]:
        entity_id = registry.async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_kleenex_{source.entry_id}_{key}"
        )
        state = hass.states.get(entity_id)
        assert state.attributes["friendly_name"] == expected
        assert state.attributes["data_source"] == "Kleenex Pollen Radar / Scottex"
    response = await hass.services.async_call(
        DOMAIN,
        "export_config",
        {"config_entry_id": entry.entry_id},
        blocking=True,
        return_response=True,
    )
    assert original.entity_id in json.loads(response["configuration"])["outPollen"]
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
