"""Local dashboard compatibility; no external data fetching."""

from homeassistant.const import Platform
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN
from .migration import async_migrate_legacy_entities
from .services import async_register_services

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass, config):
    async_register_services(hass)
    return True


async def async_setup_entry(hass, entry):
    async_migrate_legacy_entities(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])


async def async_reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)
