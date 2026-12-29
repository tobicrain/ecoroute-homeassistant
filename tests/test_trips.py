"""Fahrtenspeicher: dauerhaft, ohne Doppelte, über WebSocket abrufbar."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from custom_components.ecoroute.const import DOMAIN

from .conftest import WEBHOOK_ID


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _send(hass, client, body) -> None:
    resp = await client.post(f"/api/webhook/{WEBHOOK_ID}", json=body)
    assert resp.status == 200
    await hass.async_block_till_done()


async def _trips(hass_ws_client, hass) -> list[dict[str, Any]]:
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": "ecoroute/trips"})
    result = (await ws.receive_json())["result"]
    assert [car["name"] for car in result] == ["Dacia Bigster"]
    return result[0]["trips"]


async def test_trip_is_stored_once(hass, hass_client_no_auth, hass_ws_client, entry, payload):
    await _setup(hass, entry)
    client = await hass_client_no_auth()

    await _send(hass, client, payload)
    await _send(hass, client, payload)

    assert await _trips(hass_ws_client, hass) == [
        {
            "end": "2026-12-05T17:30:00+00:00",
            "km": 42.1,
            "l100": 7.6,
            "liters": 3.2,
            "minutes": 38,
            "fuel": "lpg",
            "price_lpg": 0.99,
            "price_petrol": 1.75,
        }
    ]


async def test_same_trip_with_later_timestamp_and_short_moves_are_ignored(
    hass, hass_client_no_auth, hass_ws_client, entry, payload
):
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    await _send(hass, client, payload)

    payload["trip"]["last"]["time"] = "2026-12-05T17:31:10Z"
    await _send(hass, client, payload)
    payload["trip"]["last"].update(km=0.1, minutes=1, time="2026-12-05T19:00:00Z")
    await _send(hass, client, payload)

    assert len(await _trips(hass_ws_client, hass)) == 1


async def test_trips_survive_reload_and_stay_sorted(hass, hass_client_no_auth, hass_ws_client, entry, payload):
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    await _send(hass, client, payload)
    payload["trip"]["last"].update(km=11.0, minutes=17, time="2026-12-04T07:00:00Z")
    await _send(hass, client, payload)

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert [trip["km"] for trip in await _trips(hass_ws_client, hass)] == [11.0, 42.1]
    assert hass.config_entries.async_loaded_entries(DOMAIN)
