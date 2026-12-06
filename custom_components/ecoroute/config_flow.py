"""Einrichtung: Fahrzeugname wählen, Kopplungs-Adresse für die App anzeigen."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import voluptuous as vol

from homeassistant.components import webhook
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.network import NoURLAvailableError

from .const import (
    CONF_NAME,
    CONF_ONLINE_MINUTES,
    CONF_WEBHOOK_ID,
    DEFAULT_NAME,
    DEFAULT_ONLINE_MINUTES,
    DOMAIN,
)


def pairing_url(hass: HomeAssistant, webhook_id: str) -> str:
    """Adresse, die die App braucht. Ohne eingestellte Adresse bleibt nur der Pfad."""
    try:
        return webhook.async_generate_url(hass, webhook_id)
    except NoURLAvailableError:
        return webhook.async_generate_path(webhook_id)


def _placeholders(hass: HomeAssistant, webhook_id: str) -> dict[str, str]:
    url = pairing_url(hass, webhook_id)
    return {"url": url, "link": f"ecoroute://pair?url={quote(url, safe='')}"}


class EcoRouteConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._name = DEFAULT_NAME
        self._webhook_id = ""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._name = user_input[CONF_NAME].strip() or DEFAULT_NAME
            self._webhook_id = webhook.async_generate_id()
            await self.async_set_unique_id(self._webhook_id)
            return await self.async_step_pair()
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required(CONF_NAME, default=DEFAULT_NAME): str})
        )

    async def async_step_pair(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title=self._name, data={CONF_NAME: self._name, CONF_WEBHOOK_ID: self._webhook_id}
            )
        return self.async_show_form(
            step_id="pair", description_placeholders=_placeholders(self.hass, self._webhook_id)
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return EcoRouteOptionsFlow()


class EcoRouteOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_ONLINE_MINUTES, DEFAULT_ONLINE_MINUTES)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {vol.Required(CONF_ONLINE_MINUTES, default=current): vol.All(vol.Coerce(int), vol.Range(min=1, max=1440))}
            ),
            description_placeholders=_placeholders(self.hass, self.config_entry.data[CONF_WEBHOOK_ID]),
        )
