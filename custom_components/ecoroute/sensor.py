"""Sensoren: Tank, Fahrzeugwerte, Fahrten, Preise, Navigation."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfLength,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

from . import EcoRouteConfigEntry
from .const import DOMAIN, SIGNAL_UPDATE
from .entity import EcoRouteEntity
from .model import EcoRouteData, Extra


@dataclass(frozen=True, kw_only=True)
class EcoRouteSensorDescription(SensorEntityDescription):
    """Beschreibung eines Sensors samt Zugriff auf die Nachricht."""

    value_fn: Callable[[EcoRouteData], StateType | datetime]
    attrs_fn: Callable[[EcoRouteData], dict[str, Any]] | None = None


KM = UnitOfLength.KILOMETERS
LITERS = UnitOfVolume.LITERS
MEASURE = SensorStateClass.MEASUREMENT
DIAG = EntityCategory.DIAGNOSTIC


def _tank_attrs(tank: Callable[[EcoRouteData], float | None], source: Callable[[EcoRouteData], str | None] | None = None):
    def attrs(d: EcoRouteData) -> dict[str, Any]:
        out: dict[str, Any] = {}
        if (t := tank(d)) is not None:
            out["tank_size_l"] = t
        if source is not None and (s := source(d)):
            out["source"] = s
        return out

    return attrs


SENSORS: tuple[EcoRouteSensorDescription, ...] = (
    # Tank
    EcoRouteSensorDescription(
        key="lpg_level", device_class=SensorDeviceClass.VOLUME_STORAGE, native_unit_of_measurement=LITERS,
        state_class=MEASURE, suggested_display_precision=1, value_fn=lambda d: d.lpg_liters,
        attrs_fn=_tank_attrs(lambda d: d.lpg_tank, lambda d: d.lpg_source),
    ),
    EcoRouteSensorDescription(
        key="lpg_level_percent", native_unit_of_measurement=PERCENTAGE, state_class=MEASURE,
        suggested_display_precision=0, value_fn=lambda d: d.lpg_percent,
    ),
    EcoRouteSensorDescription(
        key="lpg_range", device_class=SensorDeviceClass.DISTANCE, native_unit_of_measurement=KM, state_class=MEASURE,
        suggested_display_precision=0, value_fn=lambda d: d.lpg_range,
    ),
    EcoRouteSensorDescription(
        key="petrol_level", device_class=SensorDeviceClass.VOLUME_STORAGE, native_unit_of_measurement=LITERS,
        state_class=MEASURE, suggested_display_precision=1, value_fn=lambda d: d.petrol_liters,
        attrs_fn=_tank_attrs(lambda d: d.petrol_tank),
    ),
    EcoRouteSensorDescription(
        key="petrol_level_percent", native_unit_of_measurement=PERCENTAGE, state_class=MEASURE,
        suggested_display_precision=0, value_fn=lambda d: d.petrol_percent,
    ),
    EcoRouteSensorDescription(
        key="petrol_range", device_class=SensorDeviceClass.DISTANCE, native_unit_of_measurement=KM, state_class=MEASURE,
        suggested_display_precision=0, value_fn=lambda d: d.petrol_range,
    ),
    EcoRouteSensorDescription(
        key="total_range", device_class=SensorDeviceClass.DISTANCE, native_unit_of_measurement=KM, state_class=MEASURE,
        suggested_display_precision=0, value_fn=lambda d: d.total_range,
    ),
    EcoRouteSensorDescription(
        key="running_fuel", device_class=SensorDeviceClass.ENUM, options=["lpg", "petrol", "diesel"],
        value_fn=lambda d: d.running_fuel,
    ),
    # Fahrzeug
    EcoRouteSensorDescription(
        key="speed", device_class=SensorDeviceClass.SPEED, native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        state_class=MEASURE, suggested_display_precision=0, value_fn=lambda d: d.speed,
    ),
    EcoRouteSensorDescription(
        key="rpm", native_unit_of_measurement="rpm", state_class=MEASURE, suggested_display_precision=0,
        value_fn=lambda d: d.rpm,
    ),
    EcoRouteSensorDescription(
        key="coolant_temperature", device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS, state_class=MEASURE, suggested_display_precision=0,
        value_fn=lambda d: d.coolant,
    ),
    EcoRouteSensorDescription(
        key="battery_voltage", device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT, state_class=MEASURE, suggested_display_precision=1,
        value_fn=lambda d: d.voltage,
    ),
    EcoRouteSensorDescription(
        key="odometer", device_class=SensorDeviceClass.DISTANCE, native_unit_of_measurement=KM,
        state_class=SensorStateClass.TOTAL_INCREASING, suggested_display_precision=0, value_fn=lambda d: d.odometer,
    ),
    # Fahrten
    EcoRouteSensorDescription(
        key="trip_distance", device_class=SensorDeviceClass.DISTANCE, native_unit_of_measurement=KM,
        state_class=MEASURE, suggested_display_precision=1, value_fn=lambda d: d.trip_km,
    ),
    EcoRouteSensorDescription(
        key="trip_consumption", native_unit_of_measurement="l/100 km", state_class=MEASURE,
        suggested_display_precision=1, value_fn=lambda d: d.trip_l100,
    ),
    EcoRouteSensorDescription(
        key="last_trip_distance", device_class=SensorDeviceClass.DISTANCE, native_unit_of_measurement=KM,
        suggested_display_precision=1, value_fn=lambda d: d.last_trip_km,
    ),
    EcoRouteSensorDescription(
        key="last_trip_consumption", native_unit_of_measurement="l/100 km", suggested_display_precision=1,
        value_fn=lambda d: d.last_trip_l100,
    ),
    EcoRouteSensorDescription(
        key="last_trip_fuel", device_class=SensorDeviceClass.VOLUME_STORAGE, native_unit_of_measurement=LITERS,
        suggested_display_precision=2, value_fn=lambda d: d.last_trip_liters,
    ),
    EcoRouteSensorDescription(
        key="last_trip_duration", device_class=SensorDeviceClass.DURATION, native_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0, value_fn=lambda d: d.last_trip_minutes,
    ),
    EcoRouteSensorDescription(
        key="last_trip_time", device_class=SensorDeviceClass.TIMESTAMP, value_fn=lambda d: d.last_trip_time,
    ),
    # Preise
    EcoRouteSensorDescription(
        key="price_lpg", native_unit_of_measurement="€/l", state_class=MEASURE, suggested_display_precision=3,
        value_fn=lambda d: d.price_lpg,
    ),
    EcoRouteSensorDescription(
        key="price_petrol", native_unit_of_measurement="€/l", state_class=MEASURE, suggested_display_precision=3,
        value_fn=lambda d: d.price_petrol,
    ),
    EcoRouteSensorDescription(
        key="price_diesel", native_unit_of_measurement="€/l", state_class=MEASURE, suggested_display_precision=3,
        value_fn=lambda d: d.price_diesel,
    ),
    # Navigation
    EcoRouteSensorDescription(key="destination", value_fn=lambda d: d.destination),
    EcoRouteSensorDescription(
        key="remaining_distance", device_class=SensorDeviceClass.DISTANCE, native_unit_of_measurement=KM,
        suggested_display_precision=1, value_fn=lambda d: d.remaining_km,
    ),
    EcoRouteSensorDescription(key="arrival_time", device_class=SensorDeviceClass.TIMESTAMP, value_fn=lambda d: d.arrival),
    EcoRouteSensorDescription(
        key="remaining_cost", device_class=SensorDeviceClass.MONETARY, native_unit_of_measurement="EUR",
        suggested_display_precision=2, value_fn=lambda d: d.remaining_cost,
    ),
    # Diagnose
    EcoRouteSensorDescription(key="vehicle", entity_category=DIAG, value_fn=lambda d: d.vehicle_name),
    EcoRouteSensorDescription(key="obd_adapter", entity_category=DIAG, value_fn=lambda d: d.adapter),
    EcoRouteSensorDescription(key="app_version", entity_category=DIAG, value_fn=lambda d: d.app_version),
    EcoRouteSensorDescription(
        key="last_update", device_class=SensorDeviceClass.TIMESTAMP, entity_category=DIAG, value_fn=lambda d: d.sent_at,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: EcoRouteConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities(EcoRouteSensor(entry, description) for description in SENSORS)

    known: set[str] = set()

    @callback
    def add_extras(previous: EcoRouteData | None, data: EcoRouteData) -> None:
        new = [e for e in data.extras if e.id not in known]
        known.update(e.id for e in new)
        if new:
            async_add_entities(EcoRouteExtraSensor(entry, e) for e in new)

    if entry.runtime_data.data:
        add_extras(None, entry.runtime_data.data)
    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_UPDATE.format(entry.entry_id), add_extras))


class EcoRouteSensor(EcoRouteEntity, RestoreSensor):
    """Messwert aus der letzten Nachricht der App; nach einem Neustart bleibt der letzte Wert stehen."""

    entity_description: EcoRouteSensorDescription

    def __init__(self, entry: EcoRouteConfigEntry, description: EcoRouteSensorDescription) -> None:
        super().__init__(entry, description.key)
        self.entity_description = description

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if self.data is None and (last := await self.async_get_last_sensor_data()) is not None:
            value = last.native_value
            if self.device_class == SensorDeviceClass.TIMESTAMP and isinstance(value, str):
                value = dt_util.parse_datetime(value)
            self._attr_native_value = value

    @callback
    def _apply(self, data: EcoRouteData, previous: EcoRouteData | None = None) -> None:
        self._attr_native_value = self.entity_description.value_fn(data)
        if self.entity_description.attrs_fn is not None:
            self._attr_extra_state_attributes = self.entity_description.attrs_fn(data)


class EcoRouteExtraSensor(EcoRouteEntity, RestoreSensor):
    """Weiterer Messpunkt des Fahrzeugprofils: Diagnose, in Home Assistant zunächst ausgeschaltet."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, entry: EcoRouteConfigEntry, extra: Extra) -> None:
        super().__init__(entry, f"obd_{extra.id}")
        self._attr_translation_key = None
        self._extra_id = extra.id
        self._attr_name = f"OBD {extra.name}"
        self._attr_native_unit_of_measurement = extra.unit
        self._attr_state_class = SensorStateClass.MEASUREMENT if extra.unit else None
        self._attr_icon = "mdi:car-wrench"

    @callback
    def _apply(self, data: EcoRouteData, previous: EcoRouteData | None = None) -> None:
        match = next((e for e in data.extras if e.id == self._extra_id), None)
        self._attr_native_value = match.value if match else None
