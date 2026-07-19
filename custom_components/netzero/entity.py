"""Base entity for the Netzero integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import NetzeroCoordinator


class NetzeroEntity(CoordinatorEntity[NetzeroCoordinator]):
    """Base class for all Netzero entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NetzeroCoordinator) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.site_id)},
            name="Tesla Powerwall",
            manufacturer="Tesla (via Netzero)",
            model="Powerwall",
            configuration_url="https://app.netzero.energy/",
        )
