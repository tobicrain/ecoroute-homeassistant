"""Binärsensoren: Adapter verbunden, Motor, Bewegung, Navigation, App erreichbar."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from . import EcoRouteConfigEntry
from .const import CONF_ONLINE_MINUTES, DEFAULT_ONLINE_MINUTES
from .entity import EcoRouteEntity
from .model import EcoRouteData


@dataclass(frozen=True, kw_only=True)
class EcoRouteBinaryDescription(BinarySensorEntityDescription):
    value_fn: Callable[[EcoRouteData], bool | None]


BINARY_SENSORS: tuple[EcoRouteBinaryDescription, ...] = (
    EcoRouteBinaryDescription(
        key="obd_connected", device_class=BinarySensorDeviceClass.CONNECTIVITY, value_fn=lambda d: d.obd_connected
    ),
    EcoRouteBinaryDescription(
        key="engine_running", device_class=BinarySensorDeviceClass.RUNNING, value_fn=lambda d: d.engine_running
    ),
    EcoRouteBinaryDescription(key="moving", device_class=BinarySensorDeviceClass.MOVING, value_fn=lambda d: d.moving),
    EcoRouteBinaryDescription(key="navigation_active", value_fn=lambda d: d.navigating),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: EcoRouteConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    entities: list[EcoRouteEntity] = [EcoRouteBinarySensor(entry, d) for d in BINARY_SENSORS]
    entities.append(EcoRouteOnline(entry))
    async_add_entities(entities)


class EcoRouteBinarySensor(EcoRouteEntity, BinarySensorEntity):
    entity_description: EcoRouteBinaryDescription

    def __init__(self, entry: EcoRouteConfigEntry, description: EcoRouteBinaryDescription) -> None:
        super().__init__(entry, description.key)
        self.entity_description = description

    @callback
    def _apply(self, data: EcoRouteData, previous: EcoRouteData | None = None) -> None:
        self._attr_is_on = self.entity_description.value_fn(data)


class EcoRouteOnline(EcoRouteEntity, BinarySensorEntity):
    """Hat sich die App zuletzt innerhalb der eingestellten Zeit gemeldet?"""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry: EcoRouteConfigEntry) -> None:
        super().__init__(entry, "app_online")
        minutes = entry.options.get(CONF_ONLINE_MINUTES, DEFAULT_ONLINE_MINUTES)
        self._limit = timedelta(minutes=minutes)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(async_track_time_interval(self.hass, self._tick, timedelta(minutes=1)))
        self._refresh()

    @callback
    def _refresh(self) -> None:
        data = self.data
        self._attr_is_on = None if data is None else dt_util.utcnow() - data.sent_at <= self._limit

    @callback
    def _apply(self, data: EcoRouteData, previous: EcoRouteData | None = None) -> None:
        self._refresh()

    @callback
    def _tick(self, now) -> None:
        self._refresh()
        self.async_write_ha_state()
