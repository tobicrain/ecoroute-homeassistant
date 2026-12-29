"""EcoRoute: Fahrzeugdaten, Tank, Fahrten und Navigation der EcoRoute-App in Home Assistant."""

from __future__ import annotations

from dataclasses import dataclass
from http import HTTPStatus
import logging
from pathlib import Path
from typing import Any

from aiohttp import web

from homeassistant.components import webhook, websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from homeassistant.helpers.typing import ConfigType

from .const import (
    CARD_URL,
    CARD_VERSION,
    CONF_NAME,
    CONF_WEBHOOK_ID,
    DOMAIN,
    PLATFORMS,
    SCHEMA_VERSION,
    SIGNAL_UPDATE,
)
from .model import EcoRouteData, PayloadError, is_ping, parse
from .trips import TripStore, websocket_trips

_LOGGER = logging.getLogger(__name__)

type EcoRouteConfigEntry = ConfigEntry[EcoRouteRuntime]


@dataclass
class EcoRouteRuntime:
    """Laufzeitzustand eines Fahrzeugs: letzte Nachricht der App und gespeicherte Fahrten."""

    trips: TripStore
    data: EcoRouteData | None = None


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Karte für das Dashboard bereitstellen (einmal je Home Assistant)."""
    path = Path(__file__).parent / "frontend" / "ecoroute-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(path), cache_headers=False)])
    add_extra_js_url(hass, f"{CARD_URL}?v={CARD_VERSION}")
    websocket_api.async_register_command(hass, websocket_trips)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: EcoRouteConfigEntry) -> bool:
    """Webhook für die App anmelden und die Entitäten anlegen."""
    trips = TripStore(hass, entry.entry_id)
    await trips.async_load()
    entry.runtime_data = EcoRouteRuntime(trips)

    @callback
    def store_trip(previous: EcoRouteData | None, data: EcoRouteData) -> None:
        trips.async_add(data)

    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_UPDATE.format(entry.entry_id), store_trip))
    webhook.async_register(
        hass,
        DOMAIN,
        entry.title or entry.data.get(CONF_NAME, "EcoRoute"),
        entry.data[CONF_WEBHOOK_ID],
        _handler(entry),
        allowed_methods=["POST", "PUT"],
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_options_changed))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: EcoRouteConfigEntry) -> bool:
    webhook.async_unregister(hass, entry.data[CONF_WEBHOOK_ID])
    await entry.runtime_data.trips.async_save()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _options_changed(hass: HomeAssistant, entry: EcoRouteConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


def _json(status: HTTPStatus, body: dict[str, Any]) -> web.Response:
    return web.json_response(body, status=status)


def _handler(entry: EcoRouteConfigEntry):
    async def handle(hass: HomeAssistant, webhook_id: str, request: web.Request) -> web.Response:
        try:
            payload = await request.json()
        except ValueError:
            return _json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid_json"})

        if is_ping(payload):
            # Kopplung: die App erkennt daran, dass hier EcoRoute antwortet, und liest den Fahrzeugnamen.
            return _json(
                HTTPStatus.OK,
                {"ok": True, "ecoroute": SCHEMA_VERSION, "name": entry.title, "integration": CARD_VERSION},
            )

        try:
            data = parse(payload)
        except PayloadError as err:
            _LOGGER.debug("Nachricht abgelehnt: %s", err)
            return _json(HTTPStatus.UNPROCESSABLE_ENTITY, {"ok": False, "error": err.code, "message": str(err)})

        previous = entry.runtime_data.data
        entry.runtime_data.data = data
        async_dispatcher_send(hass, SIGNAL_UPDATE.format(entry.entry_id), previous, data)
        return _json(HTTPStatus.OK, {"ok": True, "ecoroute": SCHEMA_VERSION, "name": entry.title})

    return handle
