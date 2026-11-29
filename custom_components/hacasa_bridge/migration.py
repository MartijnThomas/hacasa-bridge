"""Preserve existing entity IDs and history when moving unloaded legacy adapters."""

from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import entity_sources

from .const import DOMAIN, LEGACY_DOMAIN, SPECIES


def async_migrate_legacy_entities(hass, entry):
    legacy_id = entry.data.get("legacy_entry_id")
    station = entry.data.get("legacy_station")
    if not legacy_id or not station:
        return
    registry = er.async_get(hass)
    mappings = {
        f"{station}_pollen_{species}_level": f"{entry.entry_id}_pollen_{species}_level"
        for species in SPECIES
        if entry.data.get(f"pollen_{species}")
    }
    if entry.data.get("warning_source"):
        mappings[f"{station}_nl_weather_warnings"] = f"{entry.entry_id}_nl_weather_warnings"
    pending = [
        entity
        for entity in er.async_entries_for_config_entry(registry, legacy_id)
        if entity.platform == LEGACY_DOMAIN and entity.unique_id in mappings
    ]
    if any(entity.entity_id in entity_sources(hass) for entity in pending):
        raise ConfigEntryNotReady(
            "Update Air Quality & Pollen to 2.0 and restart before migrating HaCasa sensors"
        )
    devices = dr.async_get(hass)
    for entity in pending:
        device = devices.async_get(entity.device_id) if entity.device_id else None
        if entity.area_id is None and device is not None and device.area_id is not None:
            registry.async_update_entity(entity.entity_id, area_id=device.area_id)
        registry.async_update_entity_platform(
            entity.entity_id,
            DOMAIN,
            new_config_entry_id=entry.entry_id,
            new_unique_id=mappings[entity.unique_id],
            new_device_id=None,
        )
