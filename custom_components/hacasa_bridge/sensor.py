"""Local adapters only; standardized AQI is used directly from its source."""

from .kleenex import KleenexPollenSensor, enabled_sources, track_sources
from .warnings import NLWeatherWarningSensor


async def async_setup_entry(hass, entry, async_add_entities):
    data = {**entry.data, **entry.options}
    entities = []
    if source_entry_id := data.get("kleenex_entry_id"):
        entities.extend(
            KleenexPollenSensor(entry, source_entry_id, key, source, group, species)
            for key, (source, group, species) in enabled_sources(hass, source_entry_id).items()
        )
        track_sources(hass, entry, source_entry_id)
    if data.get("warning_source"):
        entities.append(NLWeatherWarningSensor(entry, data["warning_source"]))
    async_add_entities(entities)
