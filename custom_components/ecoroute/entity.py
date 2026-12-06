"""Gemeinsame Grundlage aller EcoRoute-Entitäten."""

from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from . import EcoRouteConfigEntry
from .const import DOMAIN, SIGNAL_UPDATE
from .model import EcoRouteData


class EcoRouteEntity(Entity):
    """Entität, die bei jeder Nachricht der App neu gelesen wird (kein Abfragen)."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: EcoRouteConfigEntry, key: str) -> None:
        self._entry = entry
        self._key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="EcoRoute",
            model="Fahrzeug über die EcoRoute-App",
        )

    @property
    def data(self) -> EcoRouteData | None:
        return self._entry.runtime_data.data

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATE.format(self._entry.entry_id), self._on_message)
        )
        if self.data is not None:
            self._apply(self.data)

    @callback
    def _on_message(self, previous: EcoRouteData | None, data: EcoRouteData) -> None:
        self._apply(data, previous)
        self.async_write_ha_state()

    @callback
    def _apply(self, data: EcoRouteData, previous: EcoRouteData | None = None) -> None:
        """Wert aus der Nachricht übernehmen. Unterklassen überschreiben das."""
