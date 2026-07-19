"""Binary sensors for the Netzero (Tesla Powerwall) integration."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import NetzeroConfigEntry, NetzeroCoordinator, get_value
from .entity import NetzeroEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NetzeroConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Netzero binary sensors."""
    coordinator = entry.runtime_data
    if get_value(coordinator.data or {}, "storm_mode_active") is not None:
        async_add_entities([NetzeroStormWatchBinarySensor(coordinator)])


class NetzeroStormWatchBinarySensor(NetzeroEntity, BinarySensorEntity):
    """Reports whether Storm Watch is currently active."""

    _attr_translation_key = "storm_watch"

    def __init__(self, coordinator: NetzeroCoordinator) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.site_id}_storm_watch"

    @property
    def is_on(self) -> bool | None:
        """Return True when storm mode is active."""
        value = get_value(self.coordinator.data or {}, "storm_mode_active")
        return bool(value) if value is not None else None
