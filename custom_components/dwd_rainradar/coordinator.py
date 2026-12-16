"""Data update coordinator for DWD Rain Radar."""

# Derived in part from DWD Precipitation by Hoffmann77.
# Substantially modified for DWD Rain Radar by Turavien, 2026.
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations
import logging

from datetime import timedelta

from .runtime import RadarConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
)

from .const import SENSOR_GROUP_ROLLING, SENSOR_GROUP_TYPE
from .entity_groups import enabled_sensor_groups, radar_demand
from .engine import Engine
from .state import State

_LOGGER = logging.getLogger(__name__)

UPDATE_INTERVAL = timedelta(
    seconds=30,
)


class UpdateCoordinator(
    DataUpdateCoordinator[
        State
    ]
):
    """Coordinate DWD product updates."""

    config_entry: RadarConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: RadarConfigEntry,
        engine: Engine,
    ) -> None:
        """Initialize the coordinator."""

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="dwd_rainradar",
            update_interval=UPDATE_INTERVAL,
            always_update=True,
        )

        self._engine = engine

        self._grid_cell = tuple(
            self.config_entry.data[
                "grid_cell"
            ]
        )

        groups = enabled_sensor_groups(entry)
        self._demand = radar_demand(groups)
        self._include_hymec = SENSOR_GROUP_TYPE in groups
        if self._include_hymec:
            engine.hymec.subscribe(self._grid_cell, self._handle_background_update)

        self._engine.register_grid_cell(self._grid_cell, self._demand)
        if SENSOR_GROUP_ROLLING in self._demand:
            self._engine.register_update_callback(self._handle_background_update)

    def _handle_background_update(
        self,
    ) -> None:
        """Request an update after background data changed."""

        self.config_entry.async_create_task(
            self.hass,
            self.async_request_refresh(),
            "DWD Rain Radar background refresh",
        )

    def get_diagnostics(
        self,
    ) -> dict[str, object]:
        """Return non-sensitive runtime diagnostics."""

        diagnostics = self._engine.get_diagnostics(self.data)
        if self._include_hymec:
            diagnostics["hymecng"] = self._engine.hymec.diagnostics(self.data)
        return diagnostics

    def unregister_engine(
        self,
    ) -> None:
        """Unregister this coordinator from the shared engine."""

        if SENSOR_GROUP_ROLLING in self._demand:
            self._engine.unregister_update_callback(self._handle_background_update)

        if self._include_hymec:
            self._engine.hymec.unsubscribe(self._handle_background_update)

        self._engine.unregister_grid_cell(self._grid_cell, self._demand)

    async def _async_update_data(
        self,
    ) -> State:
        """Fetch and decode all configured products."""

        analysis = self._engine.hymec.current(self._grid_cell) if self._include_hymec else None
        state = await self._engine.async_update(
            grid_cell=self._grid_cell,
        )
        return state.with_product(analysis) if analysis is not None else state
