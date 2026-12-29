"""Ereignisse für Automatisierungen: Fahrt zu Ende, Navigation, Tanken."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EcoRouteConfigEntry
from .const import (
    EVENT_NAVIGATION_ENDED,
    EVENT_NAVIGATION_STARTED,
    EVENT_REFUELED,
    EVENT_TRIP_FINISHED,
)
from .entity import EcoRouteEntity
from .model import EcoRouteData

# Ab so viel mehr im Tank zählt es als Tanken (Liter); kleinere Sprünge sind Messrauschen.
REFUEL_MIN_LITERS = 4.0


async def async_setup_entry(
    hass: HomeAssistant, entry: EcoRouteConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([EcoRouteEvents(entry)])


class EcoRouteEvents(EcoRouteEntity, EventEntity):
    _attr_event_types = [EVENT_TRIP_FINISHED, EVENT_NAVIGATION_STARTED, EVENT_NAVIGATION_ENDED, EVENT_REFUELED]
    _attr_icon = "mdi:bell-ring-outline"

    def __init__(self, entry: EcoRouteConfigEntry) -> None:
        super().__init__(entry, "events")
        # Letzter bekannter Stand je Kraftstoff in Litern, Grundlage der Tankerkennung.
        self._levels: dict[str, float] = {}

    def _refuel(self, data: EcoRouteData) -> dict[str, float | str] | None:
        """Vergleicht mit dem letzten bekannten Stand und merkt sich den neuen.

        0 heißt hier wie „fehlt“: unbekannt. Ältere App-Fassungen senden zwischendurch 0 l; ein Vergleich nur mit
        der vorigen Nachricht machte daraus jedes Mal ein Tanken.
        """
        found = None
        for fuel in ("lpg", "petrol"):
            after = getattr(data, f"{fuel}_liters")
            if after is None or after <= 0:
                continue
            before = self._levels.get(fuel)
            self._levels[fuel] = after
            if found is None and before is not None and after - before >= REFUEL_MIN_LITERS:
                found = {"fuel": fuel, "liters_added": round(after - before, 1), "liters_now": after}
        return found

    @callback
    def _apply(self, data: EcoRouteData, previous: EcoRouteData | None = None) -> None:
        refuel = self._refuel(data)  # auch ohne Vergleich: merkt sich den Stand
        # Gleich nach dem Start gibt es keinen Vergleich: lieber kein Ereignis als ein falsches.
        if previous is None:
            return
        if data.last_trip_time and data.last_trip_time != previous.last_trip_time:
            self._trigger_event(
                EVENT_TRIP_FINISHED,
                {"distance_km": data.last_trip_km, "consumption_l100": data.last_trip_l100,
                 "liters": data.last_trip_liters, "minutes": data.last_trip_minutes},
            )
        if data.navigating and not previous.navigating:
            self._trigger_event(EVENT_NAVIGATION_STARTED, {"destination": data.destination})
        if previous.navigating and not data.navigating:
            self._trigger_event(EVENT_NAVIGATION_ENDED, {"destination": previous.destination})
        if refuel is not None:
            self._trigger_event(EVENT_REFUELED, refuel)
