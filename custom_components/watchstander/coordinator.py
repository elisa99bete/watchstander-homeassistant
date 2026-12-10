"""Asks the hub every minute, and sends it reports: when it asks, every hour, and after a change."""

from __future__ import annotations

from datetime import datetime
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import CannotConnect, InvalidAuth, WatchstanderClient
from .const import DOMAIN, POLL_INTERVAL, REPORT_COOLDOWN_SECONDS
from .figures import MachineFigures
from .report import build_report, update_entries

_LOGGER = logging.getLogger(__name__)

# How the hub names where the figures come from: Home Assistant in a container reads the whole machine's.
_KIND_DOCKER = "docker"
_KIND_HOST = "host"


class WatchstanderCoordinator(DataUpdateCoordinator[None]):
    """The connection with one hub. Read only: whatever the hub answers besides "report now" is ignored."""

    config_entry: WatchstanderConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: WatchstanderConfigEntry,
        client: WatchstanderClient,
        figures: MachineFigures,
        integration_version: str,
        installation_type: str | None,
    ) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=POLL_INTERVAL)
        self._client = client
        self._figures = figures
        self._integration_version = integration_version
        self._installation_type = installation_type
        self._kind = _KIND_DOCKER if installation_type == "Home Assistant Container" else _KIND_HOST
        self._use: dict[str, Any] | None = None
        self.last_report: datetime | None = None
        self._reports = Debouncer(
            hass,
            _LOGGER,
            cooldown=REPORT_COOLDOWN_SECONDS,
            immediate=True,
            function=self._async_send_report,
        )

    async def _async_update_data(self) -> None:
        self._use = await self.hass.async_add_executor_job(self._figures.read, dt_util.utcnow(), self._kind)
        try:
            report_now = await self._client.async_poll(self._use)
        except InvalidAuth as err:
            raise ConfigEntryAuthFailed("The hub refused the token") from err
        except CannotConnect as err:
            raise UpdateFailed(f"Cannot reach the hub: {err}") from err
        if report_now:
            await self._reports.async_call()

    @callback
    def async_request_report(self) -> None:
        """Send a report now, or a minute after the last one."""
        self.config_entry.async_create_background_task(self.hass, self._reports.async_call(), f"{DOMAIN} report")

    async def _async_send_report(self) -> None:
        report = build_report(
            integration_version=self._integration_version,
            ha_version=HA_VERSION,
            installation_type=self._installation_type,
            updates=update_entries(self.hass),
            use=self._use,
            created_at=dt_util.utcnow(),
        )
        try:
            await self._client.async_report(report)
        except InvalidAuth:
            self.config_entry.async_start_reauth(self.hass)
            return
        except CannotConnect as err:
            _LOGGER.warning("Could not send the report to the hub: %s", err)
            return
        self.last_report = dt_util.utcnow()
        self.async_update_listeners()

    async def async_shutdown(self) -> None:
        """Stop any report waiting for its turn."""
        self._reports.async_cancel()
        await super().async_shutdown()


type WatchstanderConfigEntry = ConfigEntry[WatchstanderCoordinator]
