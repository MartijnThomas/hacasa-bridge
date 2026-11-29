"""Warning imports, local configuration and retirement of the old pollen adapter."""

import json
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hacasa_bridge import async_migrate_entry
from custom_components.hacasa_bridge.config_flow import form_schema, normalize_sources
from custom_components.hacasa_bridge.const import DOMAIN, LEGACY_DOMAIN
from custom_components.hacasa_bridge.diagnostics import async_get_config_entry_diagnostics
from custom_components.hacasa_bridge.migration import async_migrate_legacy_entities


def test_compact_source_form_order_and_legacy_selection(hass):
    schema = form_schema(hass, {"aqi_source": "sensor.selected_aqi"}, importing=True)
    fields = {str(key): (key, value) for key, value in schema.schema.items()}
    assert list(fields) == [
        "name",
        "aqi_source",
        "warning_source",
        "kleenex_entry_id",
        "legacy_entry_id",
    ]
    for name in ("aqi_source", "warning_source", "kleenex_entry_id", "legacy_entry_id"):
        marker, selector = fields[name]
        assert selector.config["mode"] == "dropdown"
        assert selector.config["translation_key"] == "source"
        assert selector.config["options"][0]["value"] == "none"
        assert all(option["label"] != "—" for option in selector.config["options"])
        assert marker.default() == ("sensor.selected_aqi" if name == "aqi_source" else "none")
    assert normalize_sources({"name": "none", "aqi_source": "none"}) == {
        "name": "none",
        "aqi_source": "",
    }
    assert list(map(str, form_schema(hass).schema)) == [
        "aqi_source",
        "warning_source",
        "kleenex_entry_id",
    ]


async def test_flow_and_options(hass):
    hass.states.async_set("sensor.synthetic_aqi", "20", {"device_class": "aqi"})
    with patch("custom_components.hacasa_bridge.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert not any(str(key).startswith("pollen_") for key in result["data_schema"].schema)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"name": "Buiten", "aqi_source": "sensor.synthetic_aqi"}
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        entry = result["result"]
        await hass.async_block_till_done()
        options = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            options["flow_id"], {"aqi_source": "none"}
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert entry.options["aqi_source"] == ""


async def test_empty_flow_rejected(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}, data={}
    )
    assert result["errors"]["base"] == "no_sources"


async def test_warning_migration_preserves_id_name_area(hass, entry):
    legacy = MockConfigEntry(domain=LEGACY_DOMAIN, data={"station": "1001"})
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
        "1001_nl_weather_warnings",
        config_entry=legacy,
        device_id=device.id,
        suggested_object_id="my_existing_warning",
    )
    registry.async_update_entity(original.entity_id, name="Mijn waarschuwingen")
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
    migrated = registry.async_get(original.entity_id)
    assert migrated.platform == DOMAIN
    assert migrated.area_id == area.id
    assert migrated.name == "Mijn waarschuwingen"
    assert hass.states.get(original.entity_id).state == "0"


def test_migration_requires_old_warning_unloaded(hass, entry):
    legacy = MockConfigEntry(domain=LEGACY_DOMAIN, data={"station": "1001"})
    legacy.add_to_hass(hass)
    registry = er.async_get(hass)
    entity = registry.async_get_or_create(
        "sensor", LEGACY_DOMAIN, "1001_nl_weather_warnings", config_entry=legacy
    )
    hass.config_entries.async_update_entry(
        entry,
        data={
            "legacy_entry_id": legacy.entry_id,
            "legacy_station": "1001",
            "warning_source": "sensor.synthetic_warnings",
        },
    )
    with patch(
        "custom_components.hacasa_bridge.migration.entity_sources",
        return_value={entity.entity_id: {}},
    ):
        with pytest.raises(ConfigEntryNotReady):
            async_migrate_legacy_entities(hass, entry)
    assert registry.async_get(entity.entity_id).platform == LEGACY_DOMAIN


async def test_import_existing_entry_ignores_retired_pollen(hass):
    legacy = MockConfigEntry(
        domain=LEGACY_DOMAIN,
        title="Existing",
        data={"station": "1001"},
        options={"nl_weather_warnings": "sensor.synthetic_warnings", "pollen": True},
    )
    legacy.add_to_hass(hass)
    with patch("custom_components.hacasa_bridge.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": config_entries.SOURCE_USER},
            data={"legacy_entry_id": legacy.entry_id},
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["data"]["warning_source"] == "sensor.synthetic_warnings"
        assert not any(key.startswith("pollen_") for key in result["data"])
        await hass.async_block_till_done()


async def test_retired_options_are_removed_without_registry_deletion(hass, entry):
    registry = er.async_get(hass)
    old = registry.async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_pollen_grass_level", config_entry=entry
    )
    hass.config_entries.async_update_entry(
        entry,
        version=1,
        data={"pollen_grass": "sensor.old", "aqi_source": "sensor.synthetic_aqi"},
        options={"pollen_birch": "sensor.old_birch", "warning_source": "sensor.synthetic_warnings"},
    )
    assert await async_migrate_entry(hass, entry)
    assert entry.version == 2
    assert entry.data == {"aqi_source": "sensor.synthetic_aqi"}
    assert entry.options == {"warning_source": "sensor.synthetic_warnings"}
    assert registry.async_get(old.entity_id) is not None


async def test_options_reload_export_clears_old_pollen(hass, entry):
    hass.config_entries.async_update_entry(entry, data={"aqi_source": "sensor.synthetic_aqi"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.states.async_set("sensor.synthetic_warnings", "none", {"alerts": []})
    hass.config_entries.async_update_entry(
        entry, options={"warning_source": "sensor.synthetic_warnings"}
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
    assert json.loads(response["configuration"]) == {
        "outAqi": "sensor.synthetic_aqi",
        "outWarn": warning_id,
        "outPollen": [],
    }
    diagnostic = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostic["warnings_configured"]
    assert diagnostic["pollen_sources"] == 0
    assert entry.entry_id not in str(diagnostic)
