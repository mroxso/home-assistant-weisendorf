"""Data update coordinator for Weisendorf Digital Twin."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import DzSensor, WeisendorfDzApi, WeisendorfDzApiError
from .const import (
    DISCOVERY_INTERVAL,
    DOMAIN,
    LOCATION_CONTEXT_INTERVAL,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


class WeisendorfDzCoordinator(DataUpdateCoordinator[dict]):
    """Coordinate public DZ discovery and telemetry updates."""

    def __init__(self, hass: HomeAssistant, api: WeisendorfDzApi) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.api = api
        self.sensors: list[DzSensor] = []
        self._last_discovery: datetime | None = None
        self._last_location_context: datetime | None = None
        self._location_context: dict = {}

    async def _async_update_data(self) -> dict:
        try:
            now = datetime.now(timezone.utc)
            if not self.sensors or not self._last_discovery or now - self._last_discovery > DISCOVERY_INTERVAL:
                self.sensors = await self.api.async_discover_sensors()
                self._last_discovery = now
            if not self._last_location_context or now - self._last_location_context > LOCATION_CONTEXT_INTERVAL:
                self._location_context = await self.api.async_fetch_location_context(
                    self.hass.config.latitude, self.hass.config.longitude
                )
                self._last_location_context = now
            return {
                "measurements": await self.api.async_fetch_measurements(self.sensors),
                "location_context": self._location_context,
            }
        except WeisendorfDzApiError as err:
            if not self.sensors:
                raise ConfigEntryNotReady(str(err)) from err
            raise UpdateFailed(str(err)) from err
