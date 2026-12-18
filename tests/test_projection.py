"""Verify the DWD grid against independent PROJ reference coordinates."""

import math
import random

from pyproj import Proj
import pytest

from custom_components.dwd_rainradar.radar.dwd_projection import (
    _lonlat_to_xy,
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


# Independent reference from the DWD RV format specification,
# sections 3.1 and 3.2.2 (DE1200, WGS84).
# https://www.dwd.de/DE/leistungen/radarprodukte/formatbeschreibung_rv.pdf
_REFERENCE_PROJECTION = (
    "+proj=stere +lat_0=90 +lat_ts=60 +lon_0=10 "
    "+a=6378137 +b=6356752.3142451802 "
    "+x_0=543196.83521776402 +y_0=3622588.8619310018 "
    "+units=m +no_defs"
)

_REFERENCE_TOLERANCE = 0.00001
_BOUNDARY_OFFSET = 0.01


@pytest.mark.parametrize(
    ("latitude", "longitude"),
    [
        (91.0, 10.0),
        (-91.0, 10.0),
        (50.0, 181.0),
        (50.0, -181.0),
        (50.0, 370.0),
        (50.0, -350.0),
        (float("nan"), 10.0),
        (50.0, float("nan")),
        (float("inf"), 10.0),
        (float("-inf"), 10.0),
        (50.0, float("inf")),
        (50.0, float("-inf")),
    ],
)
def test_grid_cell_rejects_invalid_wgs84_coordinates(
    latitude: float,
    longitude: float,
) -> None:
    """Reject invalid geographic coordinates before projection."""
    with pytest.raises(ValueError, match="Invalid WGS84 coordinates"):
        get_dwd_grid_cell(latitude, longitude)


@pytest.fixture(scope="module")
def reference_projection() -> Proj:
    """Provide an independent PROJ implementation of the DWD grid."""
    return Proj(_REFERENCE_PROJECTION)


def _assert_reference_cell(
    reference: Proj,
    x: float,
    y: float,
    expected: tuple[int, int],
) -> None:
    """Compare projected coordinates and the resulting raster cell."""
    longitude, latitude = reference(x, y, inverse=True, errcheck=True)

    actual_x, actual_y = _lonlat_to_xy(longitude, latitude)

    assert math.hypot(
        actual_x - x,
        actual_y - y,
    ) <= _REFERENCE_TOLERANCE

    assert get_dwd_grid_cell(latitude, longitude) == expected


def test_grid_cell_against_proj_random_positions(
    reference_projection: Proj,
) -> None:
    """Compare 10,000 reproducible positions across the DE1200 grid."""
    rng = random.Random(334)  # noqa: S311 - Reproducible projection samples.

    for _ in range(10_000):
        row = rng.randrange(1200)
        col = rng.randrange(1100)

        x = (col + rng.uniform(-0.49, 0.49)) * 1000.0
        y = (-row + rng.uniform(-0.49, 0.49)) * 1000.0

        _assert_reference_cell(
            reference_projection,
            x,
            y,
            (row, col),
        )


def test_grid_cell_against_proj_internal_boundaries(
    reference_projection: Proj,
) -> None:
    """Check both sides of 1,000 vertical and horizontal boundaries."""
    rng = random.Random(335)  # noqa: S311 - Reproducible projection samples.

    for _ in range(1000):
        row = rng.randrange(1200)
        col = rng.randrange(1099)

        x = (col + 0.5) * 1000.0
        y = -row * 1000.0

        _assert_reference_cell(
            reference_projection,
            x - _BOUNDARY_OFFSET,
            y,
            (row, col),
        )

        _assert_reference_cell(
            reference_projection,
            x + _BOUNDARY_OFFSET,
            y,
            (row, col + 1),
        )

        row = rng.randrange(1199)
        col = rng.randrange(1100)

        x = col * 1000.0
        y = -(row + 0.5) * 1000.0

        _assert_reference_cell(
            reference_projection,
            x,
            y + _BOUNDARY_OFFSET,
            (row, col),
        )

        _assert_reference_cell(
            reference_projection,
            x,
            y - _BOUNDARY_OFFSET,
            (row + 1, col),
        )


@pytest.mark.parametrize(
    ("x", "y", "expected"),
    [
        (-500.0 + _BOUNDARY_OFFSET, -600000.0, (600, 0)),
        (1099500.0 - _BOUNDARY_OFFSET, -600000.0, (600, 1099)),
        (550000.0, 500.0 - _BOUNDARY_OFFSET, (0, 550)),
        (550000.0, -1199500.0 + _BOUNDARY_OFFSET, (1199, 550)),
    ],
)
def test_grid_cell_against_proj_inside_outer_boundaries(
    reference_projection: Proj,
    x: float,
    y: float,
    expected: tuple[int, int],
) -> None:
    """Accept positions one centimetre inside each outer edge."""
    _assert_reference_cell(
        reference_projection,
        x,
        y,
        expected,
    )


@pytest.mark.parametrize(
    ("x", "y"),
    [
        (-500.0 - _BOUNDARY_OFFSET, -600000.0),
        (1099500.0 + _BOUNDARY_OFFSET, -600000.0),
        (550000.0, 500.0 + _BOUNDARY_OFFSET),
        (550000.0, -1199500.0 - _BOUNDARY_OFFSET),
    ],
)
def test_grid_cell_against_proj_outside_outer_boundaries(
    reference_projection: Proj,
    x: float,
    y: float,
) -> None:
    """Reject positions one centimetre outside each outer edge."""
    longitude, latitude = reference_projection(
        x,
        y,
        inverse=True,
        errcheck=True,
    )

    with pytest.raises(ValueError, match="Coordinates outside DWD grid"):
        get_dwd_grid_cell(latitude, longitude)
