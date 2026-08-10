"""Sensor entities for Weisendorf Digital Twin."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Final

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfLength,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import WeisendorfDzConfigEntry
from .api import DzSensor
from .const import COUNTER_METRICS, DOMAIN, WEATHER_METRICS
from .coordinator import WeisendorfDzCoordinator


@dataclass(frozen=True, kw_only=True)
class DzEntityDescription(SensorEntityDescription):
    """Describe one public DZ metric."""

    source_metric: str


COUNTER_DESCRIPTIONS: Final = tuple(
    DzEntityDescription(
        key=metric,
        source_metric=metric,
        name=(
            f"{direction.title()} {vehicle} (last hour)"
        ),
        native_unit_of_measurement="crossings",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:counter",
    )
    for metric in COUNTER_METRICS
    for direction, vehicle in [
        (metric.split("_")[1], metric.split("_")[2].replace("person", "pedestrians").replace("motorbike", "motorcycles"))
    ]
)

WEATHER_DETAILS: Final = {
    "Temperatur": ("Temperature", SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS),
    "Luftfeuchtigkeit (rel.)": ("Relative humidity", SensorDeviceClass.HUMIDITY, PERCENTAGE),
    "Luftdruck": ("Air pressure", SensorDeviceClass.ATMOSPHERIC_PRESSURE, UnitOfPressure.HPA),
    "Niederschlag pro h": ("Precipitation rate", SensorDeviceClass.PRECIPITATION_INTENSITY, f"{UnitOfLength.MILLIMETERS}/h"),
    "Windgeschwindigkeit": ("Wind speed", SensorDeviceClass.WIND_SPEED, UnitOfSpeed.KILOMETERS_PER_HOUR),
    "Windrichtung": ("Wind direction", None, "°"),
    "Taupunkt": ("Dew point", SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS),
}
WEATHER_DESCRIPTIONS: Final = tuple(
    DzEntityDescription(
        key=metric,
        source_metric=metric,
        name=WEATHER_DETAILS[metric][0],
        device_class=WEATHER_DETAILS[metric][1],
        native_unit_of_measurement=WEATHER_DETAILS[metric][2],
        state_class=SensorStateClass.MEASUREMENT,
    )
    for metric in WEATHER_METRICS
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WeisendorfDzConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensor entities."""
    coordinator = entry.runtime_data
    entities = []
    for sensor in coordinator.sensors:
        descriptions = COUNTER_DESCRIPTIONS if sensor.kind == "counter" else WEATHER_DESCRIPTIONS
        entities.extend(WeisendorfDzSensor(coordinator, sensor, description) for description in descriptions)
    async_add_entities(entities)


class WeisendorfDzSensor(CoordinatorEntity[WeisendorfDzCoordinator], SensorEntity):
    """A current public DZ measurement."""

    entity_description: DzEntityDescription
    _attr_has_entity_name = True

    def __init__(self, coordinator: WeisendorfDzCoordinator, sensor: DzSensor, description: DzEntityDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._sensor = sensor
        slug = re.sub(r"[^a-z0-9]+", "_", sensor.name.lower()).strip("_")
        self._attr_unique_id = f"{sensor.uid}_{description.key}"
        self._attr_translation_key = None
        self._attr_name = description.name
        self._attr_suggested_object_id = f"weisendorf_{slug}_{description.key.lower()}"

    @property
    def device_info(self) -> DeviceInfo:
        """Return the DZ sensor as the device."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._sensor.uid)},
            name=self._sensor.name,
            manufacturer="Markt Weisendorf / SDS Community",
            model="Frequenzzählung" if self._sensor.kind == "counter" else "Wetterstation",
            configuration_url="https://dz.weisendorf.de/#/",
            suggested_area="Weisendorf",
        )

    @property
    def native_value(self):
        """Return the latest weather reading or the counter total for the last hour."""
        data = self.coordinator.data["measurements"].get((self._sensor.uid, self.entity_description.source_metric))
        return None if data is None else data.get("Value", data.get("Event_Value"))

    @property
    def extra_state_attributes(self):
        """Expose source timestamp and counter aggregation period."""
        data = self.coordinator.data["measurements"].get((self._sensor.uid, self.entity_description.source_metric))
        if not data:
            return None
        timestamp = data.get("LastSeen", data.get("Event_DateTimeUTC"))
        attributes = {"source_metric": self.entity_description.source_metric}
        if self._sensor.kind == "counter":
            attributes["aggregation"] = "sum over the preceding 60 minutes"
        if timestamp is not None:
            attributes["source_timestamp"] = datetime.fromtimestamp(timestamp / 1000, timezone.utc).isoformat()
        return attributes
