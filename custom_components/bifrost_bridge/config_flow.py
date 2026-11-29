"""Config flow: one instance, no input; the send interval is an option."""

from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback

from .const import CONF_INTERVAL, DOMAIN
from .diff import DEFAULT_INTERVAL, INTERVALS


class BifrostBridgeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):  # noqa: ANN001, ANN201
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="Bifrost Bridge", data={})
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):  # noqa: ANN001, ANN205
        return BifrostBridgeOptionsFlow()


class BifrostBridgeOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):  # noqa: ANN001, ANN201
        if user_input is not None:
            return self.async_create_entry(data={CONF_INTERVAL: float(user_input[CONF_INTERVAL])})
        cur = self.config_entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
        schema = vol.Schema({vol.Required(CONF_INTERVAL, default=str(cur)): vol.In([str(i) for i in INTERVALS])})
        return self.async_show_form(step_id="init", data_schema=schema)
