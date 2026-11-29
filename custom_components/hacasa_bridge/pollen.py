"""HaCasa-specific 0–3 indices derived from daily concentration sensors."""

from datetime import timedelta
from zoneinfo import ZoneInfo

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SPECIES, THRESHOLD_SOURCE
from .util import BridgeError, concentration


def pollen_level(species, value):
    if value is None:
        return None
    moderate, high = SPECIES[species]
    return 0 if value == 0 else 1 if value < moderate else 2 if value < high else 3


def pollen_attributes(source, species, today):
    if source is None or source.state in ("unknown", "unavailable"):
        raise BridgeError("Pollen source unavailable")
    attributes = source.attributes
    if (
        attributes.get("unit_of_measurement") != "grains/m³"
        or attributes.get("pollen_species") != species
    ):
        raise BridgeError("Wrong pollen species or units")
    if (
        attributes.get("aggregation") != "local calendar day mean"
        or attributes.get("forecast_date") != today
    ):
        raise BridgeError("Missing current daily forecast")
    current = concentration(source.state)
    tomorrow = concentration(
        attributes.get("concentration_tomorrow", attributes.get("state_tomorrow"))
    )
    return {
        "level": pollen_level(species, current),
        "state_tomorrow": pollen_level(species, tomorrow),
        "pollen_species": species,
        "forecast_date": today,
        "data_source": attributes.get("data_source", "Selected concentration sensor"),
        "data_type": attributes.get("data_type", "derived"),
        "source_entity": source.entity_id,
        "classification": "MeteoSwiss-derived 0–3; high and very high merged",
        "threshold_source": THRESHOLD_SOURCE,
    }


class HaCasaPollenSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:flower-pollen"
    _attr_attribution = "Classification adapted from MeteoSwiss; source data from selected sensor"

    def __init__(self, entry, species, source_entity):
        self.species = species
        self.source_entity = source_entity
        self._data = None
        self._attr_unique_id = f"{entry.entry_id}_pollen_{species}_level"
        self._attr_translation_key = f"pollen_{species}_level"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="HaCasa Bridge",
            model="Local adapters",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://github.com/MartijnThomas/hacasa-bridge",
        )

    @callback
    def _process(self):
        today = dt_util.utcnow().astimezone(ZoneInfo(self.hass.config.time_zone)).date().isoformat()
        try:
            self._data = pollen_attributes(
                self.hass.states.get(self.source_entity), self.species, today
            )
        except BridgeError:
            self._data = None

    @callback
    def _update(self, event):
        self._process()
        self.async_write_ha_state()

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_state_change_event(self.hass, [self.source_entity], self._update)
        )
        self.async_on_remove(
            async_track_time_interval(self.hass, self._update, timedelta(minutes=1))
        )
        self._process()

    @property
    def available(self):
        return self._data is not None

    @property
    def native_value(self):
        return self._data["level"] if self._data else None

    @property
    def extra_state_attributes(self):
        return {key: value for key, value in (self._data or {}).items() if key != "level"}
