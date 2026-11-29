"""NL Weather-to-HaCasa conversion, independent local updates and honest failures."""

from datetime import timedelta

import pytest
from homeassistant.core import State
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.hacasa_bridge.const import DOMAIN
from custom_components.hacasa_bridge.util import BridgeError
from custom_components.hacasa_bridge.warnings import warning_attributes


@pytest.fixture
def alert(now):
    return {
        "code": "yellow",
        "headline": "Windstoten",
        "description": "Pas op voor wind.",
        "details": "Voorbeeldtekst.",
        "onset": (now - timedelta(hours=1)).isoformat(),
        "expires": (now + timedelta(hours=1)).isoformat(),
    }


def source(alerts):
    return State("sensor.synthetic_nl_warnings", "warning", {"alerts": alerts})


def test_mapping_multiple_levels(alert, now):
    data = warning_attributes(
        source([alert, {**alert, "code": "red"}, {**alert, "code": "orange"}]), now
    )
    assert data["warning_count"] == 3
    assert [data[f"warning_{index}_level"] for index in (1, 2, 3)] == [3, 2, 1]
    assert data["warning_1_name"].startswith("Code rood:")
    assert data["warning_1_color"] == "#f44336"
    assert data["warning_1_headline"] == "Windstoten"
    assert data["warning_1_start"] == alert["onset"]
    assert data["warning_1_end"] == alert["expires"]
    assert "Voorbeeldtekst." in data["warning_1_description"]


def test_no_alerts_and_expired(alert, now):
    assert warning_attributes(source([]), now)["warning_count"] == 0
    expired = {**alert, "onset": (now - timedelta(hours=2)).isoformat(), "expires": now.isoformat()}
    assert warning_attributes(source([expired]), now)["warning_count"] == 0


def test_upcoming_and_timezone(alert, now):
    future = {**alert, "onset": (now + timedelta(minutes=30)).isoformat()}
    assert warning_attributes(source([future]), now)["warning_count"] == 1
    same_time = {**alert, "onset": "2026-11-28T16:30:00+01:00"}
    assert warning_attributes(source([same_time]), now)["warning_1_start"] == alert["onset"]


@pytest.mark.parametrize(
    "change",
    ["severity", "missing_time", "naive_time", "bad_order", "bad_description", "bad_alert"],
)
def test_invalid_not_all_clear(alert, now, change):
    if change == "severity":
        alert["code"] = "unrecognized"
    elif change == "missing_time":
        del alert["expires"]
    elif change == "naive_time":
        alert["onset"] = "2026-11-28T15:30:00"
    elif change == "bad_order":
        alert["onset"] = alert["expires"]
    elif change == "bad_description":
        alert["details"] = ["bad"]
    else:
        alert = None
    with pytest.raises(BridgeError):
        warning_attributes(source([alert]), now)


@pytest.mark.parametrize(
    "state",
    [
        None,
        State("sensor.synthetic", "unavailable"),
        State("sensor.synthetic", "unknown"),
        State("sensor.synthetic", "0", {}),
    ],
)
def test_missing_source_not_all_clear(state, now):
    with pytest.raises(BridgeError):
        warning_attributes(state, now)


async def test_updates_unavailable_recovery_and_cleanup(hass, entry, records, alert):
    source_id = "sensor.synthetic_nl_warnings"
    hass.states.async_set(source_id, "warning", {"alerts": [alert]})
    hass.config_entries.async_update_entry(entry, options={"warning_source": source_id})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_nl_weather_warnings"
    )
    state = hass.states.get(entity_id)
    assert state.state == "1"
    assert state.attributes["warning_count"] == 1
    assert state.attributes["warning_1_headline"] == "Windstoten"
    assert records.call_count == 0
    hass.states.async_set(source_id, "unavailable")
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "unavailable"
    assert hass.states.get(entity_id).attributes.get("warning_count") is None
    hass.states.async_set(source_id, "none", {"alerts": []})
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "0"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_expiration_without_source_change(hass, entry, records, alert, now, freezer):
    source_id = "sensor.synthetic_nl_warnings"
    alert["expires"] = (now + timedelta(seconds=30)).isoformat()
    hass.states.async_set(source_id, "warning", {"alerts": [alert]})
    hass.config_entries.async_update_entry(entry, options={"warning_source": source_id})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_nl_weather_warnings"
    )
    assert hass.states.get(entity_id).state == "1"
    later = now + timedelta(minutes=1)
    freezer.move_to(later)
    async_fire_time_changed(hass, later)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "0"


async def test_options_discover_alert_sensor(hass, entry):
    hass.states.async_set("sensor.synthetic_nl_warnings", "none", {"alerts": []})
    hass.states.async_set("sensor.synthetic_temperature", "12", {"unit_of_measurement": "°C"})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    validator = next(
        value for key, value in result["data_schema"].schema.items() if str(key) == "warning_source"
    )
    choices = {option["value"] for option in validator.config["options"]}
    assert "sensor.synthetic_nl_warnings" in choices
    assert "sensor.synthetic_temperature" not in choices
