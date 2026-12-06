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


def _refuel(previous: EcoRouteData, data: EcoRouteData) -> dict[str, float | str] | None:
    for fuel in ("lpg", "petrol"):
        before = getattr(previous, f"{fuel}_liters")
        after = getattr(data, f"{fuel}_liters")
        if before is not None and after is not None and after - before >= REFUEL_MIN_LITERS:
            return {"fuel": fuel, "liters_added": round(after - before, 1), "liters_now": after}
    return None


class EcoRouteEvents(EcoRouteEntity, EventEntity):
    _attr_event_types = [EVENT_TRIP_FINISHED, EVENT_NAVIGATION_STARTED, EVENT_NAVIGATION_ENDED, EVENT_REFUELED]
    _attr_icon = "mdi:bell-ring-outline"

    def __init__(self, entry: EcoRouteConfigEntry) -> None:
        super().__init__(entry, "events")

    @callback
    def _apply(self, data: EcoRouteData, previous: EcoRouteData | None = None) -> None:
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
        if (refuel := _refuel(previous, data)) is not None:
            self._trigger_event(EVENT_REFUELED, refuel)
