"""Standort des Fahrzeugs (nur, wenn die App ihn sendet)."""

from __future__ import annotations

from homeassistant.components.device_tracker import TrackerEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EcoRouteConfigEntry
from .entity import EcoRouteEntity
from .model import EcoRouteData


async def async_setup_entry(
    hass: HomeAssistant, entry: EcoRouteConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([EcoRouteTracker(entry)])


class EcoRouteTracker(EcoRouteEntity, TrackerEntity):
    _attr_icon = "mdi:car"

    def __init__(self, entry: EcoRouteConfigEntry) -> None:
        super().__init__(entry, "location")
        self._lat: float | None = None
        self._lon: float | None = None
        self._accuracy: float = 0

    @property
    def latitude(self) -> float | None:
        return self._lat

    @property
    def longitude(self) -> float | None:
        return self._lon

    @property
    def location_accuracy(self) -> float:
        return self._accuracy

    @callback
    def _apply(self, data: EcoRouteData, previous: EcoRouteData | None = None) -> None:
        # Ohne Standort in der Nachricht bleibt der letzte bekannte stehen (der Nutzer schaltet das in der App ein).
        if data.latitude is not None and data.longitude is not None:
            self._lat, self._lon = data.latitude, data.longitude
            self._accuracy = data.accuracy or 0
