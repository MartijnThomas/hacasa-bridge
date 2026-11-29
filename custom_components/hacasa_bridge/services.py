"""Export HaCasa settings using actual registered sensor IDs."""

import json

import voluptuous as vol
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, SPECIES
from .kleenex import enabled_sources


def async_register_services(hass):
    async def export(call):
        entry = hass.config_entries.async_get_entry(call.data["config_entry_id"])
        if entry is None or entry.domain != DOMAIN:
            raise HomeAssistantError("Select a HaCasa Bridge entry")
        data = {**entry.data, **entry.options}
        registry = er.async_get(hass)
        configuration = {}
        if data.get("aqi_source"):
            configuration["outAqi"] = data["aqi_source"]
        if data.get("warning_source"):
            entity_id = registry.async_get_entity_id(
                "sensor", DOMAIN, f"{entry.entry_id}_nl_weather_warnings"
            )
            entity = registry.async_get(entity_id) if entity_id else None
            if entity is not None and entity.disabled_by is None:
                configuration["outWarn"] = entity_id
        pollen = []
        for species in SPECIES:
            if not data.get(f"pollen_{species}"):
                continue
            entity_id = registry.async_get_entity_id(
                "sensor", DOMAIN, f"{entry.entry_id}_pollen_{species}_level"
            )
            entity = registry.async_get(entity_id) if entity_id else None
            if entity is not None and entity.disabled_by is None:
                pollen.append(entity_id)
        if pollen:
            configuration["outPollen"] = pollen
        if source_entry_id := data.get("kleenex_entry_id"):
            for key in enabled_sources(hass, source_entry_id):
                entity_id = registry.async_get_entity_id(
                    "sensor", DOMAIN, f"{entry.entry_id}_kleenex_{source_entry_id}_{key}"
                )
                entity = registry.async_get(entity_id) if entity_id else None
                if entity is not None and entity.disabled_by is None:
                    pollen.append(entity_id)
            configuration["outPollen"] = pollen
        return {"configuration": json.dumps(configuration, indent=2)}

    hass.services.async_register(
        DOMAIN,
        "export_config",
        export,
        schema=vol.Schema({vol.Required("config_entry_id"): str}),
        supports_response=SupportsResponse.ONLY,
    )
