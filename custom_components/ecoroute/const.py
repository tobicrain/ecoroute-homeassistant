"""Konstanten der EcoRoute-Integration."""

from __future__ import annotations

DOMAIN = "ecoroute"
PLATFORMS = ["sensor", "binary_sensor", "device_tracker", "event"]

CONF_WEBHOOK_ID = "webhook_id"
CONF_NAME = "name"
CONF_ONLINE_MINUTES = "online_minutes"

DEFAULT_NAME = "EcoRoute"
DEFAULT_ONLINE_MINUTES = 15

# Version des Nachrichtenformats, das die App sendet. Neuere Formate lehnt die Integration ab,
# statt Werte zu raten.
SCHEMA_VERSION = 1

SIGNAL_UPDATE = f"{DOMAIN}_update_{{}}"
SIGNAL_EXTRAS = f"{DOMAIN}_extras_{{}}"

CARD_URL = f"/{DOMAIN}_static/ecoroute-card.js"
CARD_VERSION = "1.0.0"

EVENT_TRIP_FINISHED = "trip_finished"
EVENT_NAVIGATION_STARTED = "navigation_started"
EVENT_NAVIGATION_ENDED = "navigation_ended"
EVENT_REFUELED = "refueled"
