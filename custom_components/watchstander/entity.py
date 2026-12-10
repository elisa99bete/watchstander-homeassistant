"""What the integration's entities share: one device, the hub."""

from __future__ import annotations

from homeassistant.const import CONF_URL, EntityCategory
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import WatchstanderCoordinator


class WatchstanderEntity(CoordinatorEntity[WatchstanderCoordinator]):
    """A diagnostic entity of the hub's device. Names come from the translations (the key)."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: WatchstanderCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Watchstander",
            manufacturer="Watchstander",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=entry.data[CONF_URL],
        )

    @property
    def available(self) -> bool:
        """Always: these entities say whether the hub answers, and when it last took a report."""
        return True
