"""Webhook, Entitäten, Ereignisse, Einrichtung und Diagnose."""

from __future__ import annotations

import copy

from homeassistant.components import webhook
from homeassistant.config_entries import ConfigEntryState, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import async_capture_events
from pytest_homeassistant_custom_component.components.diagnostics import get_diagnostics_for_config_entry

from custom_components.ecoroute.const import CONF_ONLINE_MINUTES, CONF_WEBHOOK_ID, DOMAIN

from .conftest import WEBHOOK_ID


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _send(hass, client, body, webhook_id=WEBHOOK_ID):
    resp = await client.post(f"/api/webhook/{webhook_id}", json=body)
    await hass.async_block_till_done()
    return resp


def _state(hass, entry, domain, key):
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(domain, DOMAIN, f"{entry.entry_id}_{key}")
    assert entity_id, f"{domain}.{key} nicht angelegt"
    return hass.states.get(entity_id)


async def test_setup_and_message(hass, hass_client_no_auth, entry, payload):
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    client = await hass_client_no_auth()

    assert _state(hass, entry, "sensor", "lpg_level").state == "unknown"
    resp = await _send(hass, client, payload)
    assert resp.status == 200 and (await resp.json())["ok"] is True

    lpg = _state(hass, entry, "sensor", "lpg_level")
    assert float(lpg.state) == 31.5
    assert lpg.attributes["unit_of_measurement"] == "L"
    assert lpg.attributes["tank_size_l"] == 50 and lpg.attributes["source"] == "Bus"
    assert float(_state(hass, entry, "sensor", "total_range").state) == 898.4
    assert float(_state(hass, entry, "sensor", "speed").state) == 87
    assert _state(hass, entry, "sensor", "running_fuel").state == "lpg"
    assert _state(hass, entry, "sensor", "destination").state == "Zuhause"
    assert _state(hass, entry, "sensor", "last_update").state.startswith("2026-12-06T09:50")
    assert _state(hass, entry, "binary_sensor", "moving").state == "on"
    assert _state(hass, entry, "binary_sensor", "obd_connected").state == "on"
    tracker = _state(hass, entry, "device_tracker", "location")
    assert tracker.attributes["latitude"] == 48.1 and tracker.attributes["longitude"] == 11.5


async def test_device_has_all_entities(hass, hass_client_no_auth, entry, payload):
    await _setup(hass, entry)
    device = dr.async_get(hass).async_get_device_by_identifier((DOMAIN, entry.entry_id), entry.entry_id)
    assert device and device.name == "Dacia Bigster" and device.manufacturer == "EcoRoute"
    entities = er.async_entries_for_device(er.async_get(hass), device.id)
    assert len(entities) >= 38


async def test_unknown_stays_unknown_and_navigation_clears(hass, hass_client_no_auth, entry, payload):
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    await _send(hass, client, payload)
    payload["navigation"] = {"active": False}
    payload["drive"] = {}
    await _send(hass, client, payload)
    assert _state(hass, entry, "sensor", "destination").state == "unknown"
    assert _state(hass, entry, "sensor", "speed").state == "unknown"
    assert _state(hass, entry, "binary_sensor", "navigation_active").state == "off"


async def test_ping_and_errors(hass, hass_client_no_auth, entry):
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    resp = await _send(hass, client, {"schema": 1, "ping": True})
    assert resp.status == 200
    assert await resp.json() == {"ok": True, "ecoroute": 1, "name": "Dacia Bigster", "integration": "1.0.0"}

    resp = await _send(hass, client, {"schema": 7})
    assert resp.status == 422 and (await resp.json())["error"] == "unsupported_schema"
    resp = await _send(hass, client, {"schema": 1, "drive": {"speed_kmh": "x"}})
    assert resp.status == 422 and (await resp.json())["error"] == "invalid_format"
    bad = await client.post(f"/api/webhook/{WEBHOOK_ID}", data="kein json", headers={"Content-Type": "application/json"})
    assert bad.status == 400 and (await bad.json())["error"] == "invalid_json"
    # Fehlerhafte Nachrichten ändern nichts.
    assert _state(hass, entry, "sensor", "speed").state == "unknown"


async def test_extras_become_disabled_diagnostic_sensors(hass, hass_client_no_auth, entry, payload):
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    await _send(hass, client, payload)
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_obd_engine_load")
    assert entity_id
    reg = registry.async_get(entity_id)
    assert reg.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert reg.entity_category.value == "diagnostic"


async def test_events(hass, hass_client_no_auth, entry, payload):
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    registry = er.async_get(hass)
    event_id = registry.async_get_entity_id("event", DOMAIN, f"{entry.entry_id}_events")
    seen: list[dict] = []

    def snapshot():
        state = hass.states.get(event_id)
        return state.attributes.get("event_type"), dict(state.attributes)

    # Erste Nachricht: kein Vergleich, also kein Ereignis.
    await _send(hass, client, payload)
    assert hass.states.get(event_id).attributes.get("event_type") is None

    # Neue Fahrt
    second = copy.deepcopy(payload)
    second["trip"]["last"].update(time="2026-12-06T09:55:00Z", km=10.0)
    await _send(hass, client, second)
    kind, attrs = snapshot()
    assert kind == "trip_finished" and attrs["distance_km"] == 10.0

    # Navigation endet
    third = copy.deepcopy(second)
    third["navigation"] = {"active": False}
    await _send(hass, client, third)
    assert snapshot()[0] == "navigation_ended" and snapshot()[1]["destination"] == "Zuhause"

    # Navigation beginnt
    await _send(hass, client, second)
    assert snapshot()[0] == "navigation_started"

    # Getankt: +20 l LPG
    fourth = copy.deepcopy(second)
    fourth["tank"]["lpg"]["liters"] = 50.0
    await _send(hass, client, fourth)
    kind, attrs = snapshot()
    assert kind == "refueled" and attrs["fuel"] == "lpg" and attrs["liters_added"] == 18.5

    # Kleiner Sprung ist Messrauschen
    fifth = copy.deepcopy(fourth)
    fifth["tank"]["lpg"]["liters"] = 51.0
    await _send(hass, client, fifth)
    assert snapshot()[1]["liters_added"] == 18.5 and seen == []


async def test_app_online_follows_time(hass, hass_client_no_auth, entry, payload, freezer):
    from datetime import timedelta

    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    await _setup(hass, entry)
    client = await hass_client_no_auth()
    assert _state(hass, entry, "binary_sensor", "app_online").state == "unknown"
    payload["sent_at"] = dt_util.utcnow().isoformat()
    await _send(hass, client, payload)
    assert _state(hass, entry, "binary_sensor", "app_online").state == "on"
    freezer.tick(timedelta(minutes=20))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _state(hass, entry, "binary_sensor", "app_online").state == "off"


async def test_unload_and_unknown_webhook(hass, hass_client_no_auth, entry, payload):
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
    resp = await client.post(f"/api/webhook/{WEBHOOK_ID}", json=payload)
    # Home Assistant antwortet auf unbekannte Webhooks bewusst leer.
    assert resp.status == 200 and await resp.text() in ("", "{}")


async def test_config_flow(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "Zweitwagen"})
    assert result["step_id"] == "pair"
    placeholders = result["description_placeholders"]
    assert "/api/webhook/" in placeholders["url"]
    assert placeholders["link"].startswith("ecoroute://pair?url=http")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY and result["title"] == "Zweitwagen"
    hook = result["data"][CONF_WEBHOOK_ID]
    assert len(hook) >= 32 and placeholders["url"].endswith(hook)
    await hass.async_block_till_done()


async def test_two_vehicles_are_separate(hass, hass_client_no_auth, entry, payload):
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    other = MockConfigEntry(domain=DOMAIN, title="Zweitwagen", unique_id="other-hook-xyz",
                            data={"name": "Zweitwagen", CONF_WEBHOOK_ID: "other-hook-xyz"})
    await _setup(hass, entry)
    await _setup(hass, other)
    client = await hass_client_no_auth()
    await _send(hass, client, payload)
    assert float(_state(hass, entry, "sensor", "speed").state) == 87
    assert _state(hass, other, "sensor", "speed").state == "unknown"


async def test_options_flow(hass, entry):
    await _setup(hass, entry)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM and WEBHOOK_ID in result["description_placeholders"]["url"]
    result = await hass.config_entries.options.async_configure(result["flow_id"], {CONF_ONLINE_MINUTES: 30})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_ONLINE_MINUTES] == 30 and entry.state is ConfigEntryState.LOADED


async def test_diagnostics_hide_secrets(hass, hass_client, entry, payload, hass_client_no_auth):
    await _setup(hass, entry)
    await _send(hass, await hass_client_no_auth(), payload)
    diag = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    text = str(diag)
    assert WEBHOOK_ID not in text and "48.1" not in text and "Zuhause" not in text
    assert diag["last_message"]["speed"] == 87


async def test_card_is_served(hass, hass_client_no_auth, entry):
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    resp = await client.get("/ecoroute_static/ecoroute-card.js")
    assert resp.status == 200 and "ecoroute-card" in await resp.text()
