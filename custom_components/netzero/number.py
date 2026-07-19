"""Number entities for the Netzero (Tesla Powerwall) integration."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import NetzeroConfigEntry, NetzeroCoordinator
from .entity import NetzeroEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NetzeroConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Netzero number entities."""
    async_add_entities([NetzeroBackupReserveNumber(entry.runtime_data)])


class NetzeroBackupReserveNumber(NetzeroEntity, NumberEntity):
    """Controls the Powerwall backup reserve percentage."""

    _attr_translation_key = "backup_reserve"
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator: NetzeroCoordinator) -> None:
        """Initialize the number entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.site_id}_backup_reserve"

    @property
    def native_value(self) -> float | None:
        """Return the current backup reserve percentage."""
        value = (self.coordinator.data or {}).get("backup_reserve_percent")
        return float(value) if value is not None else None

    async def async_set_native_value(self, value: float) -> None:
        """Set a new backup reserve percentage."""
        await self.coordinator.async_apply_config(
            backup_reserve_percent=int(round(value))
        )
