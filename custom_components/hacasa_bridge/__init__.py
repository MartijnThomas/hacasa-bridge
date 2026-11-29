"""Local dashboard compatibility; no external data fetching."""

from homeassistant.const import Platform
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN
from .kleenex import KLEENEX_DOMAIN
from .migration import async_migrate_legacy_entities
from .services import async_register_services

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass, config):
    async_register_services(hass)
    return True


async def async_setup_entry(hass, entry):
    data = {**entry.data, **entry.options}
    if source_entry_id := data.get("kleenex_entry_id"):
        if hass.data.get(KLEENEX_DOMAIN, {}).get(source_entry_id) is None:
            raise ConfigEntryNotReady("Load the selected Kleenex integration first")
    async_migrate_legacy_entities(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])


async def async_reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_migrate_entry(hass, entry):
    if entry.version > 2:
        return False
    if entry.version < 2:
        hass.config_entries.async_update_entry(
            entry,
            data={key: value for key, value in entry.data.items() if not key.startswith("pollen_")},
            options={
                key: value for key, value in entry.options.items() if not key.startswith("pollen_")
            },
            version=2,
        )
    return True
