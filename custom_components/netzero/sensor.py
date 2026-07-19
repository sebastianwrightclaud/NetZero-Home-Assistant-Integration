"""Sensors for the Netzero (Tesla Powerwall) integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

from .const import ATTR_WALL_CONNECTORS
from .coordinator import NetzeroConfigEntry, NetzeroCoordinator, get_value
from .entity import NetzeroEntity


@dataclass(frozen=True, kw_only=True)
class NetzeroSensorEntityDescription(SensorEntityDescription):
    """Describes a Netzero sensor."""

    value_fn: Callable[[dict[str, Any]], StateType | datetime]
    exists_fn: Callable[[dict[str, Any]], bool] = lambda data: True


def _enum_value(raw: Any, options: list[str]) -> str | None:
    """Normalize an API string to a known enum option, or None."""
    if raw is None:
        return None
    value = str(raw).strip().lower().replace(" ", "_")
    return value if value in options else None


def _timestamp_value(raw: Any) -> datetime | None:
    """Parse an ISO timestamp from the API."""
    if not raw:
        return None
    return dt_util.parse_datetime(str(raw))


SENSORS: tuple[NetzeroSensorEntityDescription, ...] = (
    NetzeroSensorEntityDescription(
        key="percentage_charged",
        translation_key="percentage_charged",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: get_value(data, "percentage_charged"),
    ),
    NetzeroSensorEntityDescription(
        key="solar_power",
        translation_key="solar_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: get_value(data, "solar_power"),
    ),
    NetzeroSensorEntityDescription(
        key="battery_power",
        translation_key="battery_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: get_value(data, "battery_power"),
    ),
    NetzeroSensorEntityDescription(
        key="load_power",
        translation_key="load_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: get_value(data, "load_power"),
    ),
    NetzeroSensorEntityDescription(
        key="grid_power",
        translation_key="grid_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: get_value(data, "grid_power"),
    ),
    NetzeroSensorEntityDescription(
        key="generator_power",
        translation_key="generator_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: get_value(data, "generator_power"),
        exists_fn=lambda data: get_value(data, "generator_power") is not None,
    ),
    NetzeroSensorEntityDescription(
        key="grid_status",
        translation_key="grid_status",
        device_class=SensorDeviceClass.ENUM,
        options=["active", "inactive"],
        value_fn=lambda data: _enum_value(
            get_value(data, "grid_status"), ["active", "inactive"]
        ),
    ),
    NetzeroSensorEntityDescription(
        key="island_status",
        translation_key="island_status",
        device_class=SensorDeviceClass.ENUM,
        options=["on_grid", "off_grid"],
        value_fn=lambda data: _enum_value(
            get_value(data, "island_status"), ["on_grid", "off_grid"]
        ),
        exists_fn=lambda data: get_value(data, "island_status") is not None,
    ),
    NetzeroSensorEntityDescription(
        key="last_update",
        translation_key="last_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: _timestamp_value(get_value(data, "timestamp")),
        exists_fn=lambda data: get_value(data, "timestamp") is not None,
    ),
)


@dataclass(frozen=True, kw_only=True)
class NetzeroWallConnectorSensorDescription(SensorEntityDescription):
    """Describes a wall connector sensor."""

    field: str


WALL_CONNECTOR_SENSORS: tuple[NetzeroWallConnectorSensorDescription, ...] = (
    NetzeroWallConnectorSensorDescription(
        key="power",
        field="wall_connector_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    NetzeroWallConnectorSensorDescription(
        key="state",
        field="wall_connector_state",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    NetzeroWallConnectorSensorDescription(
        key="fault_state",
        field="wall_connector_fault_state",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


def _wall_connectors(data: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Return the wall connector list from the latest data."""
    connectors = get_value(data or {}, ATTR_WALL_CONNECTORS)
    return connectors if isinstance(connectors, list) else []


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NetzeroConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Netzero sensors."""
    coordinator = entry.runtime_data
    data = coordinator.data or {}

    entities: list[SensorEntity] = [
        NetzeroSensor(coordinator, description)
        for description in SENSORS
        if description.exists_fn(data)
    ]

    for connector in _wall_connectors(data):
        din = connector.get("din")
        if not din:
            continue
        entities.extend(
            NetzeroWallConnectorSensor(coordinator, description, din)
            for description in WALL_CONNECTOR_SENSORS
            if description.field in connector
        )

    async_add_entities(entities)


class NetzeroSensor(NetzeroEntity, SensorEntity):
    """A Netzero site sensor."""

    entity_description: NetzeroSensorEntityDescription

    def __init__(
        self,
        coordinator: NetzeroCoordinator,
        description: NetzeroSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.site_id}_{description.key}"

    @property
    def native_value(self) -> StateType | datetime:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator.data or {})


class NetzeroWallConnectorSensor(NetzeroEntity, SensorEntity):
    """A sensor for a single Tesla Wall Connector."""

    entity_description: NetzeroWallConnectorSensorDescription

    def __init__(
        self,
        coordinator: NetzeroCoordinator,
        description: NetzeroWallConnectorSensorDescription,
        din: str,
    ) -> None:
        """Initialize the wall connector sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._din = din
        self._attr_unique_id = f"{coordinator.site_id}_{din}_{description.key}"
        short_id = din[-4:] if len(din) > 4 else din
        label = description.key.replace("_", " ")
        self._attr_name = f"Wall connector {short_id} {label}"

    @property
    def native_value(self) -> StateType:
        """Return the value for this wall connector."""
        for connector in _wall_connectors(self.coordinator.data):
            if connector.get("din") == self._din:
                return connector.get(self.entity_description.field)
        return None
