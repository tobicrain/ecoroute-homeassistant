"""Fahrtenspeicher: jede abgeschlossene Fahrt dauerhaft, unabhängig von der Aufbewahrung des Recorders."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .model import EcoRouteData

STORAGE_VERSION = 1
SAVE_DELAY_SECONDS = 30
# Kürzer ist Rangieren oder ein Verbindungsabriss, keine Fahrt.
MIN_KM = 0.2
# Die App schickt die letzte Fahrt mit jeder Nachricht erneut. Gleiche Strecke und Dauer in diesem
# Zeitraum gelten als dieselbe Fahrt, auch wenn der Zeitstempel etwas abweicht.
SAME_TRIP_WINDOW = timedelta(hours=48)


def _same(trip: dict[str, Any], km: float, minutes: float | None, end: datetime) -> bool:
    other = dt_util.parse_datetime(trip["end"])
    if other is None:
        return False
    if other == end:
        return True
    return (
        abs(trip["km"] - km) < 0.005
        and abs((trip.get("minutes") or 0) - (minutes or 0)) < 0.05
        and abs(other - end) < SAME_TRIP_WINDOW
    )


class TripStore:
    """Alle Fahrten eines Fahrzeugs in ``.storage``. Die Datei bleibt auch beim Entfernen erhalten."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.trips_{entry_id}")
        self.trips: list[dict[str, Any]] = []

    async def async_save(self) -> None:
        """Sofort schreiben, damit beim Neuladen der Integration nichts verloren geht."""
        if self.trips:
            await self._store.async_save({"trips": self.trips})

    async def async_load(self) -> None:
        data = await self._store.async_load()
        self.trips = list(data["trips"]) if data else []

    @callback
    def async_add(self, data: EcoRouteData) -> bool:
        """Die letzte Fahrt aus einer Nachricht übernehmen, falls sie neu ist."""
        end, km = data.last_trip_time, data.last_trip_km
        if end is None or km is None or km < MIN_KM:
            return False
        if any(_same(trip, km, data.last_trip_minutes, end) for trip in self.trips):
            return False
        self.trips.append(
            {
                "end": end.isoformat(),
                "km": km,
                "l100": data.last_trip_l100,
                "liters": data.last_trip_liters,
                "minutes": data.last_trip_minutes,
                "fuel": data.running_fuel,
                "price_lpg": data.price_lpg,
                "price_petrol": data.price_petrol,
            }
        )
        self.trips.sort(key=lambda trip: dt_util.parse_datetime(trip["end"]) or end)
        self._store.async_delay_save(lambda: {"trips": self.trips}, SAVE_DELAY_SECONDS)
        return True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/trips"})
@callback
def websocket_trips(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Gespeicherte Fahrten für das Dashboard, je eingerichtetem Fahrzeug."""
    connection.send_result(
        msg["id"],
        [
            {"name": entry.title, "trips": entry.runtime_data.trips.trips}
            for entry in hass.config_entries.async_loaded_entries(DOMAIN)
        ],
    )
