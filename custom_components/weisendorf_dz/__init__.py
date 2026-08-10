"""Weisendorf Digital Twin integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import WeisendorfDzApi
from .const import DOMAIN, PLATFORMS
from .coordinator import WeisendorfDzCoordinator

type WeisendorfDzConfigEntry = ConfigEntry[WeisendorfDzCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: WeisendorfDzConfigEntry) -> bool:
    """Set up Weisendorf Digital Twin from a config entry."""
    api = WeisendorfDzApi(async_get_clientsession(hass))
    coordinator = WeisendorfDzCoordinator(hass, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: WeisendorfDzConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
