"""Map markers for public Weisendorf Digital Twin sensor locations."""

from __future__ import annotations

import re

from homeassistant.components.device_tracker import TrackerEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import WeisendorfDzConfigEntry
from .api import DzSensor
from .const import COUNTER_METRICS, DOMAIN
from .coordinator import WeisendorfDzCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WeisendorfDzConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up map markers for every public DZ sensor location."""
    async_add_entities(
        WeisendorfDzLocationTracker(entry.runtime_data, sensor)
        for sensor in entry.runtime_data.sensors
        if sensor.latitude is not None and sensor.longitude is not None
    )


class WeisendorfDzLocationTracker(CoordinatorEntity[WeisendorfDzCoordinator], TrackerEntity):
    """A fixed map position for a public counter or weather station."""

    _attr_has_entity_name = True
    _attr_location_accuracy = 5

    def __init__(self, coordinator: WeisendorfDzCoordinator, sensor: DzSensor) -> None:
        super().__init__(coordinator)
        self._sensor = sensor
        slug = re.sub(r"[^a-z0-9]+", "_", sensor.name.lower()).strip("_")
        self._attr_unique_id = f"{sensor.uid}_location"
        self._attr_name = "Map location"
        self._attr_suggested_object_id = f"weisendorf_{slug}"
        self._attr_latitude = sensor.latitude
        self._attr_longitude = sensor.longitude
        self._attr_icon = "mdi:counter" if sensor.kind == "counter" else "mdi:weather-partly-cloudy"

    @property
    def device_info(self) -> DeviceInfo:
        """Associate the marker with the existing public DZ device."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._sensor.uid)},
            name=self._sensor.name,
            manufacturer="Markt Weisendorf / SDS Community",
            model="Frequenzzählung" if self._sensor.kind == "counter" else "Wetterstation",
            configuration_url="https://dz.weisendorf.de/#/",
            suggested_area="Weisendorf",
        )

    @property
    def extra_state_attributes(self) -> dict[str, str | float | int | None]:
        """Expose a compact value suitable for a map marker detail dialog."""
        measurements = self.coordinator.data["measurements"]
        attributes: dict[str, str | float | int | None] = {
            "sensor_type": "frequency counter" if self._sensor.kind == "counter" else "weather station",
        }
        if self._sensor.kind == "counter":
            values = [
                measurements.get((self._sensor.uid, metric), {}).get("Value")
                for metric in COUNTER_METRICS
            ]
            known_values = [value for value in values if value is not None]
            attributes["crossings_last_hour"] = sum(known_values) if known_values else None
        else:
            attributes["temperature_c"] = measurements.get((self._sensor.uid, "Temperatur"), {}).get("Event_Value")
        return attributes
