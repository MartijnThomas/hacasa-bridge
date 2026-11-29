"""Local adapters only; standardized AQI is used directly from its source."""

from .const import SPECIES
from .pollen import HaCasaPollenSensor
from .warnings import NLWeatherWarningSensor


async def async_setup_entry(hass, entry, async_add_entities):
    data = {**entry.data, **entry.options}
    entities = [
        HaCasaPollenSensor(entry, species, data[f"pollen_{species}"])
        for species in SPECIES
        if data.get(f"pollen_{species}")
    ]
    if data.get("warning_source"):
        entities.append(NLWeatherWarningSensor(entry, data["warning_source"]))
    async_add_entities(entities)
