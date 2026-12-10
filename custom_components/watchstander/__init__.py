"""Watchstander: Home Assistant reports its update entities to a Watchstander hub, as one more machine.

Read only: it asks the hub every minute (with how busy the machine is) and sends reports; it never runs, installs or
changes anything, whatever the hub answers.
"""

from __future__ import annotations

from datetime import datetime

from homeassistant.const import CONF_TOKEN, CONF_URL, Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import TrackStates, async_track_state_change_filtered, async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.system_info import async_get_system_info
from homeassistant.loader import async_get_integration

from .api import WatchstanderClient
from .const import DOMAIN, REPORT_INTERVAL, UPDATE_DOMAIN
from .coordinator import WatchstanderConfigEntry, WatchstanderCoordinator
from .figures import MachineFigures
from .report import changes_report

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: WatchstanderConfigEntry) -> bool:
    """Connect to the hub, and report whenever there is something new."""
    client = WatchstanderClient(async_get_clientsession(hass), entry.data[CONF_URL], entry.data[CONF_TOKEN])
    integration = await async_get_integration(hass, DOMAIN)
    system = await async_get_system_info(hass)
    coordinator = WatchstanderCoordinator(
        hass,
        entry,
        client,
        MachineFigures(),
        str(integration.version or "0.0.0"),
        system.get("installation_type"),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(coordinator.async_shutdown)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    @callback
    def update_entity_changed(event: Event) -> None:
        if changes_report(event.data.get("old_state"), event.data.get("new_state")):
            coordinator.async_request_report()

    tracker = async_track_state_change_filtered(hass, TrackStates(False, set(), {UPDATE_DOMAIN}), update_entity_changed)
    entry.async_on_unload(tracker.async_remove)

    @callback
    def every_hour(_now: datetime) -> None:
        coordinator.async_request_report()

    entry.async_on_unload(async_track_time_interval(hass, every_hour, REPORT_INTERVAL))

    # Once Home Assistant has started, every integration has made its update entities.
    @callback
    def started(_hass: HomeAssistant) -> None:
        coordinator.async_request_report()

    entry.async_on_unload(async_at_started(hass, started))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: WatchstanderConfigEntry) -> bool:
    """Stop asking and reporting."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
