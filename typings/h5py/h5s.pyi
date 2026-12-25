"""Dataspace inspection used to require scalar attributes."""

from typing import Final

SCALAR: Final[int]

class SpaceID:
    def close(self) -> None: ...
    def get_simple_extent_type(self) -> int: ...
