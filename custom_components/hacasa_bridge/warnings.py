"""Local conversion of NL Weather alerts into the HaCasa warning schema."""

from datetime import timedelta

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .util import BridgeError, timestamp

LEVELS = {
    "yellow": (1, "geel", "#ffeb3b"),
    "orange": (2, "oranje", "#ff9800"),
    "red": (3, "rood", "#f44336"),
}


def warning_attributes(source, now):
    """Preserve KNMI warning severity and validity without inventing all-clear data."""
    if source is None or source.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        raise BridgeError("Warning source is unavailable")
    alerts = source.attributes.get("alerts")
    if not isinstance(alerts, list):
        raise BridgeError("Warning source must have an alerts list")
    normalized = []
    for alert in alerts:
        if not isinstance(alert, dict):
            raise BridgeError("Invalid alert object")
        code = alert.get("code")
        if not isinstance(code, str) or code.lower() not in LEVELS:
            raise BridgeError("Unknown warning severity")
        start, end = timestamp(alert.get("onset")), timestamp(alert.get("expires"))
        if start >= end:
            raise BridgeError("Invalid warning validity period")
        if end <= now:
            continue
        level, label, color = LEVELS[code.lower()]
        headline = alert.get("headline") or alert.get("description") or f"Code {label}"
        if not isinstance(headline, str):
            raise BridgeError("Invalid warning headline")
        parts = [alert.get("description"), alert.get("details")]
        if any(value is not None and not isinstance(value, str) for value in parts):
            raise BridgeError("Invalid warning description")
        normalized.append(
            {
                "name": f"Code {label}: {headline}",
                "level": level,
                "color": color,
                "start": start.isoformat(),
                "end": end.isoformat(),
                "headline": headline,
                "description": "\n\n".join(dict.fromkeys(value for value in parts if value)),
            }
        )
    normalized.sort(key=lambda warning: (-warning["level"], warning["start"]))
    attributes = {
        "warning_count": len(normalized),
        "source_entity": source.entity_id,
        "data_source": "KNMI via NL Weather",
        "adapter": "HaCasa warning schema",
    }
    for index, warning in enumerate(normalized, 1):
        attributes.update({f"warning_{index}_{key}": value for key, value in warning.items()})
    return attributes


class NLWeatherWarningSensor(SensorEntity):
    """Listen locally to a selected NL Weather warning sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = "knmi_warnings"
    _attr_icon = "mdi:weather-cloudy-alert"
    _attr_should_poll = False
    _attr_attribution = "KNMI via NL Weather, CC BY 4.0"

    def __init__(self, entry, source_entity):
        self.source_entity = source_entity
        self._warning_attributes = None
        station = entry.entry_id
        self._attr_unique_id = f"{station}_nl_weather_warnings"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="HaCasa Bridge",
            model="HaCasa warning compatibility",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://github.com/MartijnThomas/hacasa-bridge",
        )

    @callback
    def _process_source(self):
        try:
            self._warning_attributes = warning_attributes(
                self.hass.states.get(self.source_entity), dt_util.utcnow()
            )
        except BridgeError:
            self._warning_attributes = None

    @callback
    def _handle_update(self, event):
        self._process_source()
        self.async_write_ha_state()

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_state_change_event(self.hass, [self.source_entity], self._handle_update)
        )
        self.async_on_remove(
            async_track_time_interval(self.hass, self._handle_update, timedelta(minutes=1))
        )
        self._process_source()

    @property
    def available(self):
        return self._warning_attributes is not None

    @property
    def native_value(self):
        return (
            self._warning_attributes["warning_count"]
            if self._warning_attributes is not None
            else None
        )

    @property
    def extra_state_attributes(self):
        return self._warning_attributes or {"source_entity": self.source_entity}
