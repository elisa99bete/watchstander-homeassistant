"""When the hub last took a report."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import WatchstanderConfigEntry, WatchstanderCoordinator
from .entity import WatchstanderEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WatchstanderConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the time of the last report."""
    async_add_entities([LastReport(entry.runtime_data)])


class LastReport(WatchstanderEntity, SensorEntity):
    """The time of the last report the hub took (unknown until the first)."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: WatchstanderCoordinator) -> None:
        super().__init__(coordinator, "last_report")

    @property
    def native_value(self) -> datetime | None:
        return self.coordinator.last_report
