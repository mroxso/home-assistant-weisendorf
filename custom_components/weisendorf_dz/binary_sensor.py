"""Home-location risk entities for Weisendorf Digital Twin."""

from __future__ import annotations

from typing import Final

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import WeisendorfDzConfigEntry
from .const import DOMAIN
from .coordinator import WeisendorfDzCoordinator

RISK_ENTITIES: Final = (
    BinarySensorEntityDescription(key="flood_hq100", name="HQ100 flood hazard", device_class=BinarySensorDeviceClass.SAFETY),
    BinarySensorEntityDescription(key="flood_hq_extreme", name="Extreme flood hazard", device_class=BinarySensorDeviceClass.SAFETY),
    BinarySensorEntityDescription(key="heavy_rain_flow_path", name="Heavy-rain flow path", device_class=BinarySensorDeviceClass.MOISTURE),
    BinarySensorEntityDescription(key="heavy_rain_depression", name="Heavy-rain depression", device_class=BinarySensorDeviceClass.MOISTURE),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WeisendorfDzConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up home-location context entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        [*(WeisendorfDzRiskSensor(coordinator, description) for description in RISK_ENTITIES), WeisendorfDzHeatPlanSensor(coordinator)]
    )


class WeisendorfDzHomeEntity(CoordinatorEntity[WeisendorfDzCoordinator]):
    """Base entity associated with Home Assistant's configured home location."""

    _attr_has_entity_name = True
    _attr_device_info = DeviceInfo(
        identifiers={(DOMAIN, "home_location")},
        name="Home location context",
        manufacturer="Markt Weisendorf / Bayerisches Landesamt für Umwelt",
        model="Public location data",
        configuration_url="https://dz.weisendorf.de/#/",
    )


class WeisendorfDzRiskSensor(WeisendorfDzHomeEntity, BinarySensorEntity):
    """A static public risk indication at the configured home location."""

    entity_description: BinarySensorEntityDescription

    def __init__(self, coordinator: WeisendorfDzCoordinator, description: BinarySensorEntityDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"home_location_{description.key}"

    @property
    def is_on(self) -> bool | None:
        """Return whether the configured location intersects the public layer."""
        return self.coordinator.data["location_context"].get(self.entity_description.key)

    @property
    def extra_state_attributes(self):
        """Clarify the intended interpretation of each public map layer."""
        return {
            "location": "Home Assistant configured home location",
            "source": "Bayerisches Landesamt für Umwelt",
            "updated": self.coordinator._last_location_context.isoformat() if self.coordinator._last_location_context else None,
            "note": "Planning and hazard information; not a live flood or rain warning.",
        }


class WeisendorfDzHeatPlanSensor(WeisendorfDzHomeEntity, SensorEntity):
    """The public municipal heat-plan area containing the configured location."""

    _attr_name = "Municipal heat plan area"
    _attr_icon = "mdi:home-thermometer-outline"
    _attr_unique_id = "home_location_municipal_heat_plan"

    @property
    def native_value(self) -> str | None:
        """Return the named public heat-plan area."""
        data = self.coordinator.data["location_context"].get("heat_plan")
        return None if data is None else data.get("Gebiet", data.get("Titel", data.get("gebiet")))

    @property
    def extra_state_attributes(self):
        """Return public 2045 target-scenario values for the selected area."""
        data = self.coordinator.data["location_context"].get("heat_plan")
        if data is None:
            return {"note": "The configured location is outside a published heat-plan area."}
        fields = {
            "energieBedarf": "energy_demand_kwh_per_year",
            "co2Ausstoss": "co2_tonnes_per_year",
            "durchschnBaujahr": "average_construction_year",
            "ueberwNutzung": "predominant_use",
            "Kategorien": "heat_plan_category",
            "energiemix": "energy_mix",
            "bestand": "current_inventory",
        }
        attributes = {"scenario": "Municipal heat plan 2045", "updated": self.coordinator._last_location_context.isoformat() if self.coordinator._last_location_context else None}
        attributes.update({target: data[source] for source, target in fields.items() if source in data})
        return attributes
