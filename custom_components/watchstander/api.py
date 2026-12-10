"""The hub's side of the conversation: the same endpoints a deckhand uses, with the machine's token."""

from __future__ import annotations

import asyncio
import re
from typing import Any

import aiohttp

from .const import MINIMUM_HUB_VERSION

TIMEOUT_SECONDS = 15

_VERSION = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)")


class WatchstanderError(Exception):
    """Something went wrong talking to the hub."""


class CannotConnect(WatchstanderError):
    """The hub could not be reached, or answered with an error."""


class InvalidAuth(WatchstanderError):
    """The hub refused the token (401)."""


class NotAHub(CannotConnect):
    """Something answers at the address, but it is not a Watchstander hub."""


class HubTooOld(WatchstanderError):
    """The hub predates reports from Home Assistant."""


class WatchstanderClient:
    """Asks the hub every minute and sends it reports. It never runs anything the hub answers."""

    def __init__(self, session: aiohttp.ClientSession, url: str, token: str) -> None:
        self._session = session
        self._url = url.rstrip("/")
        self._token = token

    async def async_check(self) -> str:
        """Check that the address is a hub new enough and that it takes the token; return the hub's version."""
        status = await self._request("GET", "/api/status", authorized=False)
        version = status.get("version") if isinstance(status, dict) else None
        if not isinstance(version, str):
            raise NotAHub
        match = _VERSION.match(version)
        if match and tuple(int(part) for part in match.groups()) < MINIMUM_HUB_VERSION:
            raise HubTooOld(version)
        await self.async_poll({})
        return version

    async def async_poll(self, use: dict[str, Any]) -> bool:
        """Ask the hub whether to report now, with how busy the machine is. Return whether it asked for a report."""
        answer = await self._request("POST", "/api/deckhand/poll", use)
        # The answer may also hold an action or offers: Home Assistant never takes them.
        return isinstance(answer, dict) and answer.get("reportNow") is True

    async def async_report(self, report: dict[str, Any]) -> None:
        """Send a report."""
        await self._request("POST", "/api/deckhand/report", report)

    async def _request(self, method: str, path: str, payload: dict[str, Any] | None = None, *, authorized: bool = True) -> Any:
        headers = {"Authorization": f"Bearer {self._token}"} if authorized else {}
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS):
                async with self._session.request(method, f"{self._url}{path}", json=payload, headers=headers) as response:
                    if response.status == 401:
                        raise InvalidAuth
                    if response.status == 404:
                        raise NotAHub(f"nothing at {path}")
                    if response.status >= 400:
                        raise CannotConnect(f"the hub answered {response.status} to {path}")
                    if response.status == 204:
                        return None
                    try:
                        return await response.json(content_type=None)
                    except ValueError as err:
                        raise NotAHub(f"the answer to {path} is not JSON") from err
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise CannotConnect(str(err) or type(err).__name__) from err
