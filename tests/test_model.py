"""Prüfung des Nachrichtenformats ohne Home Assistant selbst."""

from __future__ import annotations

import copy

import pytest

from custom_components.ecoroute.model import PayloadError, is_ping, parse


def test_full_payload(payload):
    data = parse(payload)
    assert data.speed == 87 and data.rpm == 2100 and data.odometer == 12345.6
    assert data.lpg_liters == 31.5 and data.lpg_percent == 63 and data.lpg_tank == 50
    assert data.petrol_range == 456.6
    assert data.total_range == pytest.approx(898.4)
    assert data.running_fuel == "lpg"
    assert data.navigating and data.destination == "Zuhause" and data.arrival.isoformat().startswith("2026-12-06T10:21")
    assert data.last_trip_time.isoformat().startswith("2026-12-05T17:30")
    assert [e.id for e in data.extras] == ["engine_load"]


def test_missing_values_stay_unknown_not_zero():
    data = parse({"schema": 1})
    assert data.speed is None and data.lpg_liters is None and data.total_range is None
    assert data.navigating is False and data.obd_connected is False and data.extras == ()


def test_navigation_values_only_while_navigating(payload):
    payload["navigation"]["active"] = False
    data = parse(payload)
    assert data.destination is None and data.remaining_km is None and data.arrival is None


@pytest.mark.parametrize(
    ("change", "code"),
    [
        (lambda p: p.update(schema=2), "unsupported_schema"),
        (lambda p: p.pop("schema"), "unsupported_schema"),
        (lambda p: p["drive"].update(speed_kmh="schnell"), "invalid_format"),
        (lambda p: p["drive"].update(speed_kmh=True), "invalid_format"),
        (lambda p: p["drive"].update(moving="ja"), "invalid_format"),
        (lambda p: p.update(drive=[1, 2]), "invalid_format"),
        (lambda p: p["navigation"].update(arrival="morgen"), "invalid_format"),
        (lambda p: p.update(extras="x"), "invalid_format"),
    ],
)
def test_rejects_bad_messages(payload, change, code):
    change(payload)
    with pytest.raises(PayloadError) as err:
        parse(payload)
    assert err.value.code == code


def test_not_an_object():
    with pytest.raises(PayloadError):
        parse(["x"])


def test_non_finite_numbers_are_unknown(payload):
    payload["drive"]["speed_kmh"] = float("nan")
    assert parse(payload).speed is None


def test_unknown_fuel_name_is_ignored(payload):
    payload["obd"]["running_fuel"] = "wasserstoff"
    assert parse(payload).running_fuel is None


def test_extras_are_limited_and_checked(payload):
    payload["extras"] = [{"id": "ok_1", "name": "A", "value": 1}, {"id": "bad id!", "name": "B", "value": 2},
                         {"name": "ohne id"}, "kaputt"] + [{"id": f"x{i}", "name": "n", "value": i} for i in range(100)]
    ids = [e.id for e in parse(payload).extras]
    assert "ok_1" in ids and "bad id!" not in ids and len(ids) <= 200


def test_is_ping():
    assert is_ping({"schema": 1, "ping": True})
    assert not is_ping({"schema": 1})
    assert not is_ping([])


def test_payload_fixture_is_not_modified(payload):
    original = copy.deepcopy(payload)
    parse(payload)
    assert payload == original
