"""Tankerkennung: Aussetzer im Tankstand sind kein Tanken."""

from __future__ import annotations

import copy

from homeassistant.helpers import entity_registry as er

from custom_components.ecoroute.const import DOMAIN

from .test_integration import _send, _setup


async def _refuels(hass, client_factory, entry, payload, fuel, levels):
    """Sendet die Tankstände nacheinander (``None`` = fehlt) und liefert die gemeldeten Tankvorgänge."""
    await _setup(hass, entry)
    client = await client_factory()
    event_id = er.async_get(hass).async_get_entity_id("event", DOMAIN, f"{entry.entry_id}_events")
    found: list[tuple[str, float]] = []
    last = None
    for level in levels:
        message = copy.deepcopy(payload)
        if level is None:
            del message["tank"][fuel]["liters"]
        else:
            message["tank"][fuel]["liters"] = level
        await _send(hass, client, message)
        state = hass.states.get(event_id)
        if state.attributes.get("event_type") == "refueled" and state.state != last:
            found.append((state.attributes["fuel"], state.attributes["liters_added"]))
        last = state.state
    return found


async def test_dropouts_to_zero_are_not_refuels(hass, hass_client_no_auth, entry, payload):
    levels = [36.67, 0.0, 36.67, 0.0, 0.0, 36.67, None, 36.67]
    assert await _refuels(hass, hass_client_no_auth, entry, payload, "petrol", levels) == []


async def test_first_value_after_a_leading_zero_is_not_a_refuel(hass, hass_client_no_auth, entry, payload):
    assert await _refuels(hass, hass_client_no_auth, entry, payload, "petrol", [0.0, 36.67]) == []


async def test_real_refuel_across_a_dropout_counts_once(hass, hass_client_no_auth, entry, payload):
    levels = [12.0, 0.0, None, 45.0, 0.0, 45.0]
    assert await _refuels(hass, hass_client_no_auth, entry, payload, "petrol", levels) == [("petrol", 33.0)]


async def test_refuel_from_nearly_empty_counts(hass, hass_client_no_auth, entry, payload):
    levels = [3.0, 0.0, 40.0]
    assert await _refuels(hass, hass_client_no_auth, entry, payload, "lpg", levels) == [("lpg", 37.0)]
