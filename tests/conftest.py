"""Gemeinsame Hilfen: Beispielnachricht der App und eingerichtete Integration."""

from __future__ import annotations

import copy
from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ecoroute.const import CONF_NAME, CONF_WEBHOOK_ID, DOMAIN

WEBHOOK_ID = "test-webhook-id-0123456789"

PAYLOAD: dict[str, Any] = {
    "schema": 1,
    "sent_at": "2026-12-06T09:50:00Z",
    "app": {"version": "1.2 (30)"},
    "vehicle": {"name": "Dacia Bigster Tribrid 150 4x4"},
    "obd": {"connected": True, "adapter": "IOS-Vlink", "running_fuel": "LPG"},
    "drive": {
        "speed_kmh": 87, "rpm": 2100, "coolant_c": 90, "voltage": 14.1, "odometer_km": 12345.6,
        "engine_running": True, "moving": True,
    },
    "tank": {
        "lpg": {"liters": 31.5, "percent": 63, "range_km": 441.8, "tank_l": 50, "source": "Bus"},
        "petrol": {"liters": 31, "percent": 62, "range_km": 456.6, "tank_l": 50},
    },
    "trip": {
        "km": 12.4, "l100": 7.9,
        "last": {"km": 42.1, "l100": 7.6, "liters": 3.2, "minutes": 38, "time": "2026-12-05T17:30:00Z"},
    },
    "prices": {"lpg": 0.99, "petrol": 1.75, "diesel": 1.65},
    "navigation": {
        "active": True, "destination": "Zuhause", "remaining_km": 18.3, "arrival": "2026-12-06T10:21:00Z",
        "remaining_cost": 1.85,
    },
    "location": {"lat": 48.1, "lon": 11.5, "accuracy": 10},
    "extras": [{"id": "engine_load", "name": "Motorlast", "unit": "%", "value": 43.1}],
}


@pytest.fixture
def payload() -> dict[str, Any]:
    return copy.deepcopy(PAYLOAD)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Custom-Integrationen in den Tests zulassen."""


@pytest.fixture
def entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, title="Dacia Bigster", unique_id=WEBHOOK_ID,
        data={CONF_NAME: "Dacia Bigster", CONF_WEBHOOK_ID: WEBHOOK_ID},
    )
