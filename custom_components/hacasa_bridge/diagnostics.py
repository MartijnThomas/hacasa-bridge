"""Diagnostic status without sensor IDs or personal configuration."""

from .const import SPECIES


async def async_get_config_entry_diagnostics(hass, entry):
    data = {**entry.data, **entry.options}
    return {
        "aqi_configured": bool(data.get("aqi_source")),
        "warnings_configured": bool(data.get("warning_source")),
        "pollen_species": [species for species in SPECIES if data.get(f"pollen_{species}")],
        "legacy_import": bool(data.get("legacy_entry_id")),
        "kleenex_configured": bool(data.get("kleenex_entry_id")),
    }
