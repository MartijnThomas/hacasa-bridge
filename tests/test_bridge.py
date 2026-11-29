"""Pollen conversion, source selection, export and backwards-compatible handover."""

import json
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.core import State
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hacasa_bridge.const import DOMAIN, LEGACY_DOMAIN
from custom_components.hacasa_bridge.diagnostics import async_get_config_entry_diagnostics
from custom_components.hacasa_bridge.migration import async_migrate_legacy_entities
from custom_components.hacasa_bridge.pollen import pollen_attributes, pollen_level
from custom_components.hacasa_bridge.util import BridgeError


@pytest.fixture
def source_state(hass, now):
    entity_id = "sensor.synthetic_grass_concentration"
    hass.states.async_set(
        entity_id,
        "20",
        {
            "unit_of_measurement": "grains/m³",
            "pollen_species": "grass",
            "aggregation": "local calendar day mean",
            "forecast_date": "2026-11-28",
            "concentration_tomorrow": 50,
            "data_type": "model",
            "data_source": "Synthetic test",
        },
    )
    return entity_id


@pytest.mark.parametrize(
    "species,moderate,high",
    [
        ("alder", 11, 70),
        ("birch", 11, 70),
        ("grass", 20, 50),
        ("mugwort", 6, 15),
        ("ragweed", 6, 11),
    ],
)
def test_species_boundaries(species, moderate, high):
    assert pollen_level(species, None) is None
    assert pollen_level(species, 0) == 0
    assert pollen_level(species, moderate - 0.1) == 1
    assert pollen_level(species, moderate) == 2
    assert pollen_level(species, high - 0.1) == 2
    assert pollen_level(species, high) == 3


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "unavailable",
        "units",
        "species",
        "aggregation",
        "stale",
        "tomorrow",
        "negative",
        "nan",
    ],
)
def test_invalid_pollen_not_zero(hass, source_state, change):
    original = hass.states.get(source_state)
    attributes = dict(original.attributes)
    value = original.state
    if change == "missing":
        state = None
    elif change == "unavailable":
        state = State(source_state, "unavailable", attributes)
    else:
        if change == "units":
            attributes["unit_of_measurement"] = "µg/m³"
        elif change == "species":
            attributes["pollen_species"] = "birch"
        elif change == "aggregation":
            attributes["aggregation"] = "instantaneous"
        elif change == "stale":
            attributes["forecast_date"] = "2026-11-27"
        elif change == "tomorrow":
            attributes["concentration_tomorrow"] = None
        elif change == "negative":
            value = "-1"
        else:
            value = "nan"
        state = State(source_state, value, attributes)
    with pytest.raises(BridgeError):
        pollen_attributes(state, "grass", "2026-11-28")


async def test_pollen_updates_and_export(hass, entry, source_state):
    hass.config_entries.async_update_entry(
        entry, data={"pollen_grass": source_state, "aqi_source": "sensor.synthetic_aqi"}
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_pollen_grass_level"
    )
    assert hass.states.get(entity_id).state == "2"
    assert hass.states.get(entity_id).attributes["state_tomorrow"] == 3
    registry.async_update_entity(entity_id, new_entity_id="sensor.renamed_grass")
    await hass.async_block_till_done()
    response = await hass.services.async_call(
        DOMAIN,
        "export_config",
        {"config_entry_id": entry.entry_id},
        blocking=True,
        return_response=True,
    )
    assert json.loads(response["configuration"]) == {
        "outAqi": "sensor.synthetic_aqi",
        "outPollen": ["sensor.renamed_grass"],
    }
    hass.states.async_set(source_state, "unavailable")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.renamed_grass").state == "unavailable"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_flow_and_options(hass, source_state):
    with patch("custom_components.hacasa_bridge.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"name": "Buiten", "pollen_grass": source_state}
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        entry = result["result"]
        await hass.async_block_till_done()
        options = await hass.config_entries.options.async_init(entry.entry_id)
        options = await hass.config_entries.options.async_configure(
            options["flow_id"], {"pollen_grass": ""}
        )
        assert options["type"] is FlowResultType.CREATE_ENTRY


async def test_empty_flow_rejected(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}, data={}
    )
    assert result["errors"]["base"] == "no_sources"


async def test_migration_preserves_entity_name_id_area_and_history(hass, entry, source_state):
    legacy = MockConfigEntry(domain=LEGACY_DOMAIN, title="Legacy", data={"station": "1001"})
    legacy.add_to_hass(hass)
    area = ar.async_get(hass).async_create("Buiten")
    devices = dr.async_get(hass)
    device = devices.async_get_or_create(
        config_entry_id=legacy.entry_id, identifiers={(LEGACY_DOMAIN, "1001_weather")}
    )
    devices.async_update_device(device.id, area_id=area.id)
    registry = er.async_get(hass)
    original = registry.async_get_or_create(
        "sensor",
        LEGACY_DOMAIN,
        "1001_pollen_grass_level",
        config_entry=legacy,
        device_id=device.id,
        suggested_object_id="my_existing_pollen",
    )
    registry.async_update_entity(original.entity_id, name="Mijn pollen")
    hass.config_entries.async_update_entry(
        entry,
        data={
            "legacy_entry_id": legacy.entry_id,
            "legacy_station": "1001",
            "pollen_grass": source_state,
        },
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    migrated = registry.async_get(original.entity_id)
    assert migrated.platform == DOMAIN
    assert migrated.config_entry_id == entry.entry_id
    assert migrated.name == "Mijn pollen"
    assert migrated.area_id == area.id
    assert hass.states.get(original.entity_id).state == "2"


async def test_options_reload_and_warning_export(hass, entry, source_state):
    hass.config_entries.async_update_entry(entry, data={"pollen_grass": source_state})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.states.async_set("sensor.synthetic_warnings", "none", {"alerts": []})
    hass.config_entries.async_update_entry(
        entry, options={"pollen_grass": "", "warning_source": "sensor.synthetic_warnings"}
    )
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    warning_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_nl_weather_warnings"
    )
    assert hass.states.get(warning_id).state == "0"
    response = await hass.services.async_call(
        DOMAIN,
        "export_config",
        {"config_entry_id": entry.entry_id},
        blocking=True,
        return_response=True,
    )
    assert json.loads(response["configuration"]) == {"outWarn": warning_id}
    diagnostic = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostic["warnings_configured"]
    assert not diagnostic["pollen_species"]
    assert entry.entry_id not in str(diagnostic)


async def test_warning_id_migrates_too(hass, entry):
    legacy = MockConfigEntry(domain=LEGACY_DOMAIN, data={"station": "1001"})
    legacy.add_to_hass(hass)
    registry = er.async_get(hass)
    original = registry.async_get_or_create(
        "sensor",
        LEGACY_DOMAIN,
        "1001_nl_weather_warnings",
        config_entry=legacy,
        suggested_object_id="my_existing_warning",
    )
    hass.states.async_set("sensor.synthetic_warnings", "none", {"alerts": []})
    hass.config_entries.async_update_entry(
        entry,
        data={
            "legacy_entry_id": legacy.entry_id,
            "legacy_station": "1001",
            "warning_source": "sensor.synthetic_warnings",
        },
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get(original.entity_id).platform == DOMAIN
    assert hass.states.get(original.entity_id).state == "0"


def test_migration_requires_old_entities_unloaded(hass, entry, source_state):
    legacy = MockConfigEntry(domain=LEGACY_DOMAIN, data={"station": "1001"})
    legacy.add_to_hass(hass)
    registry = er.async_get(hass)
    entity = registry.async_get_or_create(
        "sensor", LEGACY_DOMAIN, "1001_pollen_grass_level", config_entry=legacy
    )
    hass.config_entries.async_update_entry(
        entry,
        data={
            "legacy_entry_id": legacy.entry_id,
            "legacy_station": "1001",
            "pollen_grass": source_state,
        },
    )
    with patch(
        "custom_components.hacasa_bridge.migration.entity_sources",
        return_value={entity.entity_id: {}},
    ):
        with pytest.raises(ConfigEntryNotReady):
            async_migrate_legacy_entities(hass, entry)
    assert registry.async_get(entity.entity_id).platform == LEGACY_DOMAIN


async def test_import_existing_entry(hass, source_state):
    legacy = MockConfigEntry(
        domain=LEGACY_DOMAIN,
        title="Existing",
        data={"station": "1001"},
        options={"nl_weather_warnings": "sensor.synthetic_warnings", "pollen": True},
    )
    legacy.add_to_hass(hass)
    registered = er.async_get(hass).async_get_or_create(
        "sensor",
        LEGACY_DOMAIN,
        "1001_pollen_grass_concentration",
        config_entry=legacy,
        suggested_object_id="synthetic_grass_concentration",
    )
    with patch("custom_components.hacasa_bridge.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": config_entries.SOURCE_USER},
            data={"legacy_entry_id": legacy.entry_id},
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["data"]["warning_source"] == "sensor.synthetic_warnings"
        assert result["data"]["pollen_grass"] == registered.entity_id
        await hass.async_block_till_done()
