"""Setting up the connection in the UI."""

from collections.abc import Generator
from typing import Any
from unittest.mock import patch

import aiohttp
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.watchstander.const import DOMAIN

from .conftest import HUB


@pytest.fixture(autouse=True)
def no_setup() -> Generator[None]:
    """The flow only: the entry it makes is not set up."""
    with patch("custom_components.watchstander.async_setup_entry", return_value=True):
        yield


def hub(aioclient_mock: AiohttpClientMocker, status: dict[str, Any] | None = None, poll: dict[str, Any] | None = None) -> None:
    aioclient_mock.get(f"{HUB}/api/status", **(status or {"json": {"version": "0.27.0", "updates": 0}}))
    aioclient_mock.post(f"{HUB}/api/deckhand/poll", **(poll or {"json": {"reportNow": False}}))


async def start(hass: HomeAssistant) -> dict[str, Any]:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return result


async def test_a_hub_that_takes_the_token_is_kept(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    hub(aioclient_mock)
    result = await start(hass)

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: f" {HUB}/ ", CONF_TOKEN: "secret"})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "192.0.2.10"
    assert result["data"] == {CONF_URL: HUB, CONF_TOKEN: "secret"}
    poll = next(call for call in aioclient_mock.mock_calls if str(call[1]).endswith("/api/deckhand/poll"))
    assert poll[3]["Authorization"] == "Bearer secret"


@pytest.mark.parametrize(
    ("status", "poll", "error"),
    [
        ({"exc": aiohttp.ClientError()}, None, "cannot_connect"),
        ({"status": 404}, None, "not_a_hub"),
        ({"text": "<html>a router</html>"}, None, "not_a_hub"),
        ({"json": {"version": "0.26.0"}}, None, "hub_too_old"),
        (None, {"status": 401}, "invalid_auth"),
        (None, {"status": 500}, "cannot_connect"),
    ],
)
async def test_explains_what_went_wrong(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    status: dict[str, Any] | None,
    poll: dict[str, Any] | None,
    error: str,
) -> None:
    hub(aioclient_mock, status, poll)
    result = await start(hass)

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: HUB, CONF_TOKEN: "secret"})

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}


async def test_an_address_without_its_scheme_is_refused(hass: HomeAssistant) -> None:
    result = await start(hass)

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: "192.0.2.10:8780", CONF_TOKEN: "secret"})

    assert result["errors"] == {CONF_URL: "invalid_url"}


async def test_a_hub_is_set_up_once(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    MockConfigEntry(domain=DOMAIN, data={CONF_URL: HUB, CONF_TOKEN: "secret"}).add_to_hass(hass)
    hub(aioclient_mock)
    result = await start(hass)

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: HUB, CONF_TOKEN: "other"})

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_a_new_token_after_the_hub_refused_the_old_one(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_URL: HUB, CONF_TOKEN: "old"})
    entry.add_to_hass(hass)
    hub(aioclient_mock)

    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_TOKEN: "new"})

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data == {CONF_URL: HUB, CONF_TOKEN: "new"}
