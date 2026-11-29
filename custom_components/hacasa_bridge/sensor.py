"""Local adapters only; standardized AQI is used directly from its source."""

from homeassistant.helpers.translation import async_get_translations

from .const import DOMAIN
from .kleenex import DEFAULT_NAMES, KleenexPollenSensor, enabled_sources, track_sources
from .warnings import NLWeatherWarningSensor


async def async_setup_entry(hass, entry, async_add_entities):
    data = {**entry.data, **entry.options}
    entities = []
    if source_entry_id := data.get("kleenex_entry_id"):
        translations = await async_get_translations(hass, hass.config.language, "entity", [DOMAIN])
        names = {
            key: translations.get(f"component.{DOMAIN}.entity.sensor.pollen_{key}.name", fallback)
            for key, fallback in DEFAULT_NAMES.items()
        }
        entities.extend(
            KleenexPollenSensor(entry, source_entry_id, key, source, group, species, names)
            for key, (source, group, species) in enabled_sources(hass, source_entry_id).items()
        )
        track_sources(hass, entry, source_entry_id)
    if data.get("warning_source"):
        entities.append(NLWeatherWarningSensor(entry, data["warning_source"]))
    async_add_entities(entities)
