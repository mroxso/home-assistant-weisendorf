"""Config flow for Weisendorf Digital Twin."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow

from .const import DOMAIN


class WeisendorfDzConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for the public Weisendorf sensors."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Create the single public-data entry."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="Weisendorf Digital Twin", data={})
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))
