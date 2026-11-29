"""Adapt enabled Kleenex entities using locally available provider classifications."""

from datetime import date, timedelta
from zoneinfo import ZoneInfo

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .util import BridgeError

KLEENEX_DOMAIN = "kleenex_pollenradar"
KLEENEX_NAME = "Kleenex Pollen Radar"
GROUPS = ("trees", "grass", "weeds")
LEVELS = {"low": 1, "moderate": 2, "high": 3, "very-high": 3}
DEFAULT_NAMES = {
    "trees": "Trees (total)",
    "grass": "Grasses (total)",
    "weeds": "Weeds (total)",
    "poaceae": "Grasses",
}


def pollen_display_name(group, species, names):
    if not species:
        return names[group]
    name = species.strip()
    if name.casefold() == "poaceae":
        return names["poaceae"]
    return name[:1].upper() + name[1:]


def enabled_sources(hass, source_entry_id):
    registry = er.async_get(hass)
    sources = {}
    for entity in er.async_entries_for_config_entry(registry, source_entry_id):
        if entity.platform != KLEENEX_DOMAIN or entity.disabled_by is not None:
            continue
        prefix = f"{source_entry_id}-{KLEENEX_NAME}"
        if not entity.unique_id.startswith(prefix):
            continue
        suffix = entity.unique_id.removeprefix(prefix)
        for group in GROUPS:
            if suffix in (group, f"{group}_level"):
                key, species, kind = group, None, "level" if suffix.endswith("_level") else "value"
            elif suffix.startswith(f"{group}_details-") and suffix.endswith(("-level", "-value")):
                species, kind = suffix.removeprefix(f"{group}_details-").rsplit("-", 1)
                key = f"{group}_details-{species}"
            else:
                continue
            if key not in sources or kind == "level":
                sources[key] = (entity, group, species)
    return sources


def provider_level(day, group, species):
    if species is None:
        value = day.get(f"{group}_level")
    else:
        details = day.get(f"{group}_details", [])
        if not isinstance(details, list):
            return None
        item = next(
            (item for item in details if isinstance(item, dict) and item.get("name") == species),
            {},
        )
        value = item.get("level")
    return LEVELS.get(value) if isinstance(value, str) else None


def kleenex_attributes(coordinator, group, species, today):
    data = getattr(coordinator, "data", None)
    if not isinstance(data, dict) or data.get("error") or not coordinator.last_update_success:
        raise BridgeError("Kleenex source unavailable")
    days = data.get("pollen")
    if not isinstance(days, list):
        raise BridgeError("Missing Kleenex forecast")
    tomorrow = (date.fromisoformat(today) + timedelta(days=1)).isoformat()
    by_date = {str(day.get("date")): day for day in days if isinstance(day, dict)}
    current = provider_level(by_date.get(today, {}), group, species)
    if current is None:
        raise BridgeError("Missing current Kleenex classification")
    return {
        "level": current,
        "state_tomorrow": provider_level(by_date.get(tomorrow, {}), group, species),
        "forecast_date": today,
        "pollen_species": species or group,
        "data_source": "Kleenex Pollen Radar / Scottex",
        "data_type": "provider forecast",
        "classification": "Kleenex low=1, moderate=2, high/very-high=3; no inferred zero",
    }


class KleenexPollenSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:flower-pollen"
    _attr_attribution = "Pollen forecast and classification from Kleenex / Scottex"

    def __init__(self, entry, source_entry_id, key, source, group, species, names):
        self.source_entity = source.entity_id
        self._data = None
        self.source_entry_id = source_entry_id
        self.pollen_group = group
        self.pollen_species = species
        self._attr_unique_id = f"{entry.entry_id}_kleenex_{source_entry_id}_{key}"
        self._attr_translation_key = None
        self._attr_name = pollen_display_name(group, species, names)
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
        source = self.hass.states.get(self.source_entity)
        coordinator = self.hass.data.get(KLEENEX_DOMAIN, {}).get(self.source_entry_id)
        registry_entry = er.async_get(self.hass).async_get(self.source_entity)
        today = dt_util.utcnow().astimezone(ZoneInfo(self.hass.config.time_zone)).date().isoformat()
        try:
            if (
                source is None
                or source.state in ("unknown", "unavailable")
                or registry_entry is None
                or registry_entry.disabled_by is not None
            ):
                raise BridgeError("Selected Kleenex entity unavailable")
            self._data = kleenex_attributes(
                coordinator, self.pollen_group, self.pollen_species, today
            )
            self._data["source_entity"] = self.source_entity
        except BridgeError:
            self._data = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        registry = er.async_get(self.hass)
        registered = registry.async_get(self.entity_id)
        if registered is not None:
            options = registered.options.get(DOMAIN, {})
            managed_name = options.get("pollen_display_name")
            if registered.name is None or registered.name == managed_name:
                registry.async_update_entity(self.entity_id, name=self._attr_name)
                registry.async_update_entity_options(
                    self.entity_id, DOMAIN, {**options, "pollen_display_name": self._attr_name}
                )
        self.async_on_remove(
            async_track_state_change_event(self.hass, [self.source_entity], self._update)
        )
        self.async_on_remove(
            async_track_time_interval(self.hass, self._update, timedelta(minutes=1))
        )
        self._process()
        coordinator = self.hass.data.get(KLEENEX_DOMAIN, {}).get(self.source_entry_id)
        if coordinator is not None:
            self.async_on_remove(coordinator.async_add_listener(self._coordinator_update))

    @callback
    def _coordinator_update(self):
        self._update(None)

    @callback
    def _update(self, event):
        self._process()
        self.async_write_ha_state()

    @property
    def available(self):
        return self._data is not None

    @property
    def native_value(self):
        return self._data["level"] if self._data else None

    @property
    def extra_state_attributes(self):
        return {key: value for key, value in (self._data or {}).items() if key != "level"}


def track_sources(hass, entry, source_entry_id):
    known = {source[0].entity_id for source in enabled_sources(hass, source_entry_id).values()}
    cancel = None

    @callback
    def changed(event):
        nonlocal cancel
        entity_id = event.data.get("entity_id")
        source = er.async_get(hass).async_get(entity_id) if entity_id else None
        if entity_id not in known and not (
            source is not None
            and source.platform == KLEENEX_DOMAIN
            and source.config_entry_id == source_entry_id
        ):
            return
        if cancel is not None:
            cancel()
        cancel = async_call_later(hass, 1, reload_entry)

    async def reload_entry(now):
        nonlocal cancel
        cancel = None
        await hass.config_entries.async_reload(entry.entry_id)

    @callback
    def cleanup():
        if cancel is not None:
            cancel()

    entry.async_on_unload(hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, changed))
    entry.async_on_unload(cleanup)
