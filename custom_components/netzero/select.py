"""Select entities for the Netzero (Tesla Powerwall) integration."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import ENERGY_EXPORT_MODES, OPERATIONAL_MODES
from .coordinator import NetzeroConfigEntry, NetzeroCoordinator
from .entity import NetzeroEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NetzeroConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Netzero select entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            NetzeroSelect(
                coordinator, "operational_mode", "operational_mode", OPERATIONAL_MODES
            ),
            NetzeroSelect(
                coordinator, "energy_exports", "energy_exports", ENERGY_EXPORT_MODES
            ),
        ]
    )


class NetzeroSelect(NetzeroEntity, SelectEntity):
    """A select entity backed by a Netzero config field."""

    def __init__(
        self,
        coordinator: NetzeroCoordinator,
        key: str,
        translation_key: str,
        options: list[str],
    ) -> None:
        """Initialize the select entity."""
        super().__init__(coordinator)
        self._key = key
        self._attr_translation_key = translation_key
        self._attr_options = options
        self._attr_unique_id = f"{coordinator.site_id}_{key}"

    @property
    def current_option(self) -> str | None:
        """Return the currently selected option."""
        value = (self.coordinator.data or {}).get(self._key)
        return value if value in self.options else None

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        await self.coordinator.async_apply_config(**{self._key: option})
