"""Nachrichtenformat der EcoRoute-App (Schema 1) und seine Prüfung.

Die App sendet bei jedem Abgleich den ganzen Zustand als JSON. Unbekannte Werte fehlen oder sind ``null``: Sie werden
nie als 0 gelesen. Was nicht zum Schema passt, wird abgelehnt, nicht geraten.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import math
from typing import Any

from homeassistant.util import dt as dt_util

from .const import SCHEMA_VERSION


class PayloadError(ValueError):
    """Die Nachricht passt nicht zum Format."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class Extra:
    """Zusätzlicher Messpunkt des Fahrzeugprofils (meist ungeprüft)."""

    id: str
    name: str
    unit: str | None
    value: float | None


@dataclass(frozen=True, slots=True)
class EcoRouteData:
    """Zustand von Fahrzeug und App zum Zeitpunkt der Nachricht."""

    sent_at: datetime
    app_version: str | None = None
    vehicle_name: str | None = None
    adapter: str | None = None
    obd_connected: bool = False
    running_fuel: str | None = None

    speed: float | None = None
    rpm: float | None = None
    coolant: float | None = None
    voltage: float | None = None
    odometer: float | None = None
    engine_running: bool | None = None
    moving: bool | None = None

    lpg_liters: float | None = None
    lpg_percent: float | None = None
    lpg_range: float | None = None
    lpg_tank: float | None = None
    lpg_source: str | None = None
    petrol_liters: float | None = None
    petrol_percent: float | None = None
    petrol_range: float | None = None
    petrol_tank: float | None = None

    trip_km: float | None = None
    trip_l100: float | None = None
    last_trip_km: float | None = None
    last_trip_l100: float | None = None
    last_trip_liters: float | None = None
    last_trip_minutes: float | None = None
    last_trip_time: datetime | None = None

    price_lpg: float | None = None
    price_petrol: float | None = None
    price_diesel: float | None = None

    navigating: bool = False
    destination: str | None = None
    remaining_km: float | None = None
    arrival: datetime | None = None
    remaining_cost: float | None = None

    latitude: float | None = None
    longitude: float | None = None
    accuracy: float | None = None

    extras: tuple[Extra, ...] = field(default_factory=tuple)

    @property
    def total_range(self) -> float | None:
        """Gesamtreichweite aus beiden Tanks, sobald mindestens einer bekannt ist."""
        parts = [r for r in (self.lpg_range, self.petrol_range) if r is not None]
        return round(sum(parts), 1) if parts else None


def _section(payload: dict[str, Any], key: str) -> dict[str, Any]:
    value = payload.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise PayloadError("invalid_format", f"„{key}“ muss ein Objekt sein")
    return value


def _num(section: dict[str, Any], key: str) -> float | None:
    value = section.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PayloadError("invalid_format", f"„{key}“ muss eine Zahl sein")
    if not math.isfinite(value):
        return None
    return float(value)


def _bool(section: dict[str, Any], key: str) -> bool | None:
    value = section.get(key)
    if value is None:
        return None
    if not isinstance(value, bool):
        raise PayloadError("invalid_format", f"„{key}“ muss wahr oder falsch sein")
    return value


def _text(section: dict[str, Any], key: str, limit: int = 200) -> str | None:
    value = section.get(key)
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise PayloadError("invalid_format", f"„{key}“ muss Text sein")
    return value[:limit]


def _time(section: dict[str, Any], key: str) -> datetime | None:
    text = _text(section, key)
    if text is None:
        return None
    parsed = dt_util.parse_datetime(text)
    if parsed is None:
        raise PayloadError("invalid_format", f"„{key}“ ist keine Zeitangabe")
    return dt_util.as_utc(parsed) if parsed.tzinfo else parsed.replace(tzinfo=dt_util.UTC)


def is_ping(payload: Any) -> bool:
    """Kopplungsanfrage der App: prüft nur, ob hier eine EcoRoute-Integration antwortet."""
    return isinstance(payload, dict) and payload.get("ping") is True


def check_schema(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise PayloadError("invalid_format", "Die Nachricht muss ein JSON-Objekt sein")
    schema = payload.get("schema")
    if schema != SCHEMA_VERSION:
        raise PayloadError(
            "unsupported_schema",
            f"Format {schema!r} wird nicht unterstützt (erwartet: {SCHEMA_VERSION}). Integration oder App aktualisieren.",
        )
    return payload


def parse(payload: Any, *, now: datetime | None = None) -> EcoRouteData:
    """Wandelt die Nachricht der App in ``EcoRouteData``."""
    payload = check_schema(payload)
    app = _section(payload, "app")
    vehicle = _section(payload, "vehicle")
    obd = _section(payload, "obd")
    drive = _section(payload, "drive")
    tank = _section(payload, "tank")
    lpg = _section(tank, "lpg")
    petrol = _section(tank, "petrol")
    trip = _section(payload, "trip")
    last = _section(trip, "last")
    prices = _section(payload, "prices")
    nav = _section(payload, "navigation")
    loc = _section(payload, "location")

    extras: list[Extra] = []
    raw_extras = payload.get("extras") or []
    if not isinstance(raw_extras, list):
        raise PayloadError("invalid_format", "„extras“ muss eine Liste sein")
    for item in raw_extras[:200]:
        if not isinstance(item, dict):
            continue
        ident = _text(item, "id", 60)
        name = _text(item, "name", 80)
        if ident and name and ident.replace("_", "").isalnum():
            extras.append(Extra(ident, name, _text(item, "unit", 20), _num(item, "value")))

    sent = _time(payload, "sent_at") or now or dt_util.utcnow()
    running_fuel = _text(obd, "running_fuel", 20)
    if running_fuel is not None:
        running_fuel = running_fuel.lower()
        if running_fuel not in ("lpg", "petrol", "diesel"):
            running_fuel = None

    navigating = bool(_bool(nav, "active"))
    return EcoRouteData(
        sent_at=sent,
        app_version=_text(app, "version", 40),
        vehicle_name=_text(vehicle, "name"),
        adapter=_text(obd, "adapter", 80),
        obd_connected=bool(_bool(obd, "connected")),
        running_fuel=running_fuel,
        speed=_num(drive, "speed_kmh"),
        rpm=_num(drive, "rpm"),
        coolant=_num(drive, "coolant_c"),
        voltage=_num(drive, "voltage"),
        odometer=_num(drive, "odometer_km"),
        engine_running=_bool(drive, "engine_running"),
        moving=_bool(drive, "moving"),
        lpg_liters=_num(lpg, "liters"),
        lpg_percent=_num(lpg, "percent"),
        lpg_range=_num(lpg, "range_km"),
        lpg_tank=_num(lpg, "tank_l"),
        lpg_source=_text(lpg, "source"),
        petrol_liters=_num(petrol, "liters"),
        petrol_percent=_num(petrol, "percent"),
        petrol_range=_num(petrol, "range_km"),
        petrol_tank=_num(petrol, "tank_l"),
        trip_km=_num(trip, "km"),
        trip_l100=_num(trip, "l100"),
        last_trip_km=_num(last, "km"),
        last_trip_l100=_num(last, "l100"),
        last_trip_liters=_num(last, "liters"),
        last_trip_minutes=_num(last, "minutes"),
        last_trip_time=_time(last, "time"),
        price_lpg=_num(prices, "lpg"),
        price_petrol=_num(prices, "petrol"),
        price_diesel=_num(prices, "diesel"),
        navigating=navigating,
        destination=_text(nav, "destination") if navigating else None,
        remaining_km=_num(nav, "remaining_km") if navigating else None,
        arrival=_time(nav, "arrival") if navigating else None,
        remaining_cost=_num(nav, "remaining_cost") if navigating else None,
        latitude=_num(loc, "lat"),
        longitude=_num(loc, "lon"),
        accuracy=_num(loc, "accuracy"),
        extras=tuple(extras),
    )
