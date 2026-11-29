"""Diagnostic status without sensor IDs or personal configuration."""

from .kleenex import enabled_sources


async def async_get_config_entry_diagnostics(hass, entry):
    data = {**entry.data, **entry.options}
    return {
        "aqi_configured": bool(data.get("aqi_source")),
        "warnings_configured": bool(data.get("warning_source")),
        "pollen_sources": len(enabled_sources(hass, data["kleenex_entry_id"]))
        if data.get("kleenex_entry_id")
        else 0,
        "legacy_import": bool(data.get("legacy_entry_id")),
        "kleenex_configured": bool(data.get("kleenex_entry_id")),
    }
