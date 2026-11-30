"""Typed runtime data for one radar configuration entry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntry

if TYPE_CHECKING:  # pragma: no cover (forward reference)
    from .coordinator import UpdateCoordinator


@dataclass
class MyData:
    """Runtime data owned by Home Assistant for this location."""

    coordinator: UpdateCoordinator


type RadarConfigEntry = ConfigEntry[MyData]
