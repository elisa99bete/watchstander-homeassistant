"""Asking the hub and reporting to it, once set up."""

from datetime import timedelta
from typing import Any

from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import CONF_TOKEN, CONF_URL, STATE_OFF, STATE_ON, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.watchstander.const import DOMAIN

from .conftest import FIGURES, HUB

ADD_ON = {"friendly_name": "Example add-on", "installed_version": "1.0.0", "latest_version": "1.0.1"}


async def set_up(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_URL: HUB, CONF_TOKEN: "secret"})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


def calls(aioclient_mock: AiohttpClientMocker, path: str) -> list[Any]:
    return [call for call in aioclient_mock.mock_calls if str(call[1]).endswith(path)]


async def test_asks_with_the_figures_and_reports_every_update_entity(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, figures: None
) -> None:
    hass.states.async_set("update.example_add_on", STATE_ON, ADD_ON)
    aioclient_mock.post(f"{HUB}/api/deckhand/poll", json={"reportNow": False, "action": None})
    aioclient_mock.post(f"{HUB}/api/deckhand/report", status=204)

    entry = await set_up(hass)

    assert entry.state is ConfigEntryState.LOADED
    poll = calls(aioclient_mock, "/api/deckhand/poll")[0]
    assert poll[2] == FIGURES
    assert poll[3]["Authorization"] == "Bearer secret"

    report = calls(aioclient_mock, "/api/deckhand/report")[0][2]
    assert report["deckhandVersion"] == "0.1.1"
    assert report["use"] == FIGURES
    assert report["homeAssistant"]["updates"] == [
        {
            "entityId": "update.example_add_on",
            "title": "Example add-on",
            "installedVersion": "1.0.0",
            "latestVersion": "1.0.1",
            "skippedVersion": None,
            "releaseUrl": None,
        }
    ]
    assert hass.states.get("binary_sensor.watchstander_hub_connection").state == STATE_ON
    assert hass.states.get("sensor.watchstander_last_report").state != STATE_UNKNOWN


async def test_a_change_is_reported_at_most_once_a_minute(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, figures: None
) -> None:
    hass.states.async_set("update.example_add_on", STATE_ON, ADD_ON)
    aioclient_mock.post(f"{HUB}/api/deckhand/poll", json={"reportNow": False})
    aioclient_mock.post(f"{HUB}/api/deckhand/report", status=204)
    await set_up(hass)
    assert len(calls(aioclient_mock, "/api/deckhand/report")) == 1

    # Installed: right after the first report, so it waits for the minute to pass.
    hass.states.async_set("update.example_add_on", STATE_OFF, {**ADD_ON, "installed_version": "1.0.1"})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(calls(aioclient_mock, "/api/deckhand/report")) == 1

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
    await hass.async_block_till_done(wait_background_tasks=True)
    reports = calls(aioclient_mock, "/api/deckhand/report")
    assert len(reports) == 2
    assert reports[1][2]["homeAssistant"]["updates"][0]["installedVersion"] == "1.0.1"


async def test_a_refused_token_asks_for_a_new_one(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, figures: None
) -> None:
    aioclient_mock.post(f"{HUB}/api/deckhand/poll", status=401)

    entry = await set_up(hass)

    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert any(flow["context"]["source"] == SOURCE_REAUTH for flow in flows)


async def test_a_hub_that_cannot_be_reached_is_tried_again(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, figures: None
) -> None:
    aioclient_mock.post(f"{HUB}/api/deckhand/poll", status=502)

    entry = await set_up(hass)

    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert calls(aioclient_mock, "/api/deckhand/report") == []
