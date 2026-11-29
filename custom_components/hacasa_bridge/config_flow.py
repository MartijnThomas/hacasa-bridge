"""Configure local sensors or import an earlier combined installation."""

import hashlib
import json

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, LEGACY_DOMAIN, NAME, SPECIES
from .kleenex import KLEENEX_DOMAIN


def form_schema(hass, current=None, importing=False):
    current = current or {}
    states = hass.states.async_all("sensor")
    schema = {}
    kleenex_entries = {"": "—"}
    kleenex_entries.update(
        {entry.entry_id: entry.title for entry in hass.config_entries.async_entries(KLEENEX_DOMAIN)}
    )
    selected_kleenex = current.get("kleenex_entry_id", "")
    if selected_kleenex:
        kleenex_entries.setdefault(selected_kleenex, selected_kleenex)
    schema[vol.Optional("kleenex_entry_id", default=selected_kleenex)] = vol.In(kleenex_entries)
    if importing:
        entries = {"": "—"}
        entries.update(
            {
                entry.entry_id: entry.title
                for entry in hass.config_entries.async_entries(LEGACY_DOMAIN)
            }
        )
        schema[vol.Optional("legacy_entry_id", default="")] = vol.In(entries)
        schema[vol.Optional("name", default=NAME)] = str
    for key in ("aqi_source", "warning_source", *(f"pollen_{species}" for species in SPECIES)):
        choices = {"": "—"}
        for state in states:
            attributes = state.attributes
            if key == "aqi_source":
                match = attributes.get("device_class") == "aqi"
            elif key == "warning_source":
                match = "alerts" in attributes
            else:
                match = (
                    attributes.get("pollen_species") == key.removeprefix("pollen_")
                    and attributes.get("unit_of_measurement") == "grains/m³"
                )
            if match:
                choices[state.entity_id] = state.name
        selected = current.get(key, "")
        if selected:
            choices.setdefault(selected, selected)
        schema[vol.Optional(key, default=selected)] = vol.In(choices)
    return vol.Schema(schema)


class BridgeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            data = dict(user_input)
            legacy_id = data.get("legacy_entry_id")
            if legacy_id:
                old = self.hass.config_entries.async_get_entry(legacy_id)
                if old is None or old.domain != LEGACY_DOMAIN:
                    errors["base"] = "no_sources"
                else:
                    station = old.data.get("station")
                    data["legacy_station"] = station
                    registry = er.async_get(self.hass)
                    data["warning_source"] = data.get("warning_source") or old.options.get(
                        "nl_weather_warnings", ""
                    )
                    data["aqi_source"] = (
                        data.get("aqi_source")
                        or (
                            registry.async_get_entity_id(
                                "sensor", LEGACY_DOMAIN, f"{station}_weather_us_aqi"
                            )
                            if old.options.get("weather_aqi", False)
                            else ""
                        )
                        or ""
                    )
                    for species in SPECIES:
                        key = f"pollen_{species}"
                        data[key] = (
                            data.get(key)
                            or (
                                registry.async_get_entity_id(
                                    "sensor",
                                    LEGACY_DOMAIN,
                                    f"{station}_pollen_{species}_concentration",
                                )
                                if old.options.get("pollen", False)
                                else ""
                            )
                            or ""
                        )
            if not errors and any(
                data.get(key)
                for key in (
                    "kleenex_entry_id",
                    "aqi_source",
                    "warning_source",
                    *(f"pollen_{species}" for species in SPECIES),
                )
            ):
                unique = hashlib.sha256(
                    json.dumps(
                        {key: value for key, value in data.items() if key != "name"}, sort_keys=True
                    ).encode()
                ).hexdigest()
                await self.async_set_unique_id(unique)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=data.get("name") or NAME, data=data)
            errors["base"] = "no_sources"
        return self.async_show_form(
            step_id="user", data_schema=form_schema(self.hass, importing=True), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return BridgeOptionsFlow()


class BridgeOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=form_schema(
                self.hass, {**self.config_entry.data, **self.config_entry.options}
            ),
        )
