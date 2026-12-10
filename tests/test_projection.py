"""Verify the DWD grid against independent PROJ reference coordinates."""

import pytest

from custom_components.dwd_rainradar.radar.dwd_projection import (
    get_dwd_grid_cell,
)


@pytest.mark.parametrize(
    ("latitude", "longitude", "expected"),
    [
        # Centres of the first and last grid cells.
        (55.858389752368, 1.472196484961, (0, 0)),
        (45.689189135207, 16.575682198371, (1199, 1099)),
        # One metre inside the outer grid boundaries.
        (55.862079714239, 1.463319302243, (0, 0)),
        (45.684614948259, 16.580858975478, (1199, 1099)),
        # One metre on either side of internal pixel boundaries.
        (55.854699087715, 1.481071634730, (0, 0)),
        (55.854701694031, 1.481102568822, (0, 1)),
        (55.854681687745, 1.481076268306, (1, 0)),
        (55.854684294058, 1.481107202382, (1, 1)),
        # Geographic reference locations.
        (52.52, 13.405, (416, 784)),
        (48.137, 11.575, (936, 669)),
        (50.7983, 6.0244, (613, 249)),
    ],
)
def test_grid_cell_reference_coordinates(
    latitude: float,
    longitude: float,
    expected: tuple[int, int],
) -> None:
    """Select the containing pixel using independent geodetic references."""
    assert get_dwd_grid_cell(latitude, longitude) == expected


@pytest.mark.parametrize(
    ("latitude", "longitude"),
    [
        # One metre outside the west, east, north and south edges.
        (55.857735887865, 1.464446945074),
        (55.841089934882, 18.730445313211),
        (55.862748469981, 1.471034282856),
        (45.696880456408, 3.572862416732),
    ],
)
def test_grid_cell_rejects_outside_coordinates(
    latitude: float,
    longitude: float,
) -> None:
    """Reject coordinates beyond the physical outer grid boundaries."""
    with pytest.raises(ValueError, match="Coordinates outside DWD grid"):
        get_dwd_grid_cell(latitude, longitude)
