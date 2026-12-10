"""Whether the hub answers."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import WatchstanderConfigEntry, WatchstanderCoordinator
from .entity import WatchstanderEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WatchstanderConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the hub connection."""
    async_add_entities([HubConnection(entry.runtime_data)])


class HubConnection(WatchstanderEntity, BinarySensorEntity):
    """On while the hub answers the ask of every minute."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: WatchstanderCoordinator) -> None:
        super().__init__(coordinator, "hub_connection")

    @property
    def is_on(self) -> bool:
        return self.coordinator.last_update_success
