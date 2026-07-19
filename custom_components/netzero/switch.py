"""Switch entities for the Netzero (Tesla Powerwall) integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import NetzeroConfigEntry, NetzeroCoordinator
from .entity import NetzeroEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NetzeroConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Netzero switch entities."""
    async_add_entities([NetzeroGridChargingSwitch(entry.runtime_data)])


class NetzeroGridChargingSwitch(NetzeroEntity, SwitchEntity):
    """Enables or disables charging the Powerwall from the grid."""

    _attr_translation_key = "grid_charging"

    def __init__(self, coordinator: NetzeroCoordinator) -> None:
        """Initialize the switch."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.site_id}_grid_charging"

    @property
    def is_on(self) -> bool | None:
        """Return True when grid charging is enabled."""
        value = (self.coordinator.data or {}).get("grid_charging")
        return bool(value) if value is not None else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable grid charging."""
        await self.coordinator.async_apply_config(grid_charging=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable grid charging."""
        await self.coordinator.async_apply_config(grid_charging=False)
