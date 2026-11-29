"""Configure local sensors or import an earlier combined installation."""

import hashlib
import json

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig, SelectSelectorMode

from .const import DOMAIN, LEGACY_DOMAIN, NAME
from .kleenex import KLEENEX_DOMAIN


def source_selector(choices):
    return SelectSelector(
        SelectSelectorConfig(
            options=[{"value": "none", "label": "Do not use"}]
            + [{"value": key, "label": label} for key, label in choices.items()],
            mode=SelectSelectorMode.DROPDOWN,
            translation_key="source",
        )
    )


def normalize_sources(data):
    return {
        key: ""
        if key in ("aqi_source", "warning_source", "kleenex_entry_id", "legacy_entry_id")
        and value == "none"
        else value
        for key, value in data.items()
    }


def form_schema(hass, current=None, importing=False):
    current = current or {}
    states = hass.states.async_all("sensor")
    schema = {}
    if importing:
        schema[vol.Optional("name", default=current.get("name", NAME))] = str
    for key in ("aqi_source", "warning_source"):
        choices = {}
        for state in states:
            attributes = state.attributes
            if key == "aqi_source":
                match = attributes.get("device_class") == "aqi"
            else:
                match = "alerts" in attributes
            if match:
                choices[state.entity_id] = state.name
        selected = current.get(key) or "none"
        if selected != "none":
            choices.setdefault(selected, selected)
        schema[vol.Optional(key, default=selected)] = source_selector(choices)
    kleenex_entries = {
        entry.entry_id: entry.title for entry in hass.config_entries.async_entries(KLEENEX_DOMAIN)
    }
    selected_kleenex = current.get("kleenex_entry_id") or "none"
    if selected_kleenex != "none":
        kleenex_entries.setdefault(selected_kleenex, selected_kleenex)
    schema[vol.Optional("kleenex_entry_id", default=selected_kleenex)] = source_selector(
        kleenex_entries
    )
    if importing:
        entries = {
            entry.entry_id: entry.title
            for entry in hass.config_entries.async_entries(LEGACY_DOMAIN)
        }
        selected_legacy = current.get("legacy_entry_id") or "none"
        if selected_legacy != "none":
            entries.setdefault(selected_legacy, selected_legacy)
        schema[vol.Optional("legacy_entry_id", default=selected_legacy)] = source_selector(entries)
    return vol.Schema(schema)


class BridgeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 2

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            data = normalize_sources(user_input)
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
            if not errors and any(
                data.get(key)
                for key in (
                    "kleenex_entry_id",
                    "aqi_source",
                    "warning_source",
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
            step_id="user",
            data_schema=form_schema(self.hass, current=user_input, importing=True),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return BridgeOptionsFlow()


class BridgeOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=normalize_sources(user_input))
        return self.async_show_form(
            step_id="init",
            data_schema=form_schema(
                self.hass, {**self.config_entry.data, **self.config_entry.options}
            ),
        )
