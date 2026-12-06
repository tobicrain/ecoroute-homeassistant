"""Diagnosedaten ohne Kopplungsadresse und Standort."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import EcoRouteConfigEntry

REDACT = {"webhook_id", "latitude", "longitude", "accuracy", "destination"}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: EcoRouteConfigEntry) -> dict[str, Any]:
    data = entry.runtime_data.data
    return {
        "entry": async_redact_data(dict(entry.data), REDACT),
        "options": dict(entry.options),
        "last_message": async_redact_data(asdict(data), REDACT) if data else None,
    }
