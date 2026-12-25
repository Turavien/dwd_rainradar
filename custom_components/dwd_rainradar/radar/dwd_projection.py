"""DWD ODIM-H5 stereographic projection."""

import math


_RS_A = 6378137.0
_RS_B = 6356752.3142451802
_RS_E2 = 1 - (_RS_B / _RS_A) ** 2
_RS_E = math.sqrt(_RS_E2)

_RS_LAT_TS = math.radians(60.0)
_RS_LON_0 = 10.0

_sin_lat_ts = math.sin(_RS_LAT_TS)
_cos_lat_ts = math.cos(_RS_LAT_TS)

_RS_M_C = (
    _cos_lat_ts
    / math.sqrt(
        1 - _RS_E2 * _sin_lat_ts ** 2
    )
)

_RS_T_C = (
    math.tan(
        math.pi / 4 - _RS_LAT_TS / 2
    )
    /
    (
        (
            1 - _RS_E * _sin_lat_ts
        )
        /
        (
            1 + _RS_E * _sin_lat_ts
        )
    ) ** (_RS_E / 2)
)

_PROJ_X0 = 543196.83521776402
_PROJ_Y0 = 3622588.8619310022

LL_LON = 3.5669946350078914
LL_LAT = 45.696425377390064

_GRID_ROWS = 1200
_GRID_COLS = 1100
GRID_SHAPE = (_GRID_ROWS, _GRID_COLS)

GRID_SIZE = 1000.0


def matches_projection(definition: str) -> bool:
    """Match the numeric parameters used to convert station coordinates."""
    parameters = {}
    for token in definition.split():
        if token.startswith("+") and "=" in token:
            key, value = token[1:].split("=", 1)
            if key in parameters:
                return False
            parameters[key] = value
    expected = {
        "lat_0": 90.0, "lat_ts": math.degrees(_RS_LAT_TS), "lon_0": _RS_LON_0,
        "a": _RS_A, "b": _RS_B, "x_0": _PROJ_X0, "y_0": _PROJ_Y0,
    }
    if parameters.get("proj") != "stere" or parameters.get("units") != "m":
        return False
    try:
        return all(math.isclose(float(parameters[key]), value, rel_tol=1e-10, abs_tol=1e-7)
                   for key, value in expected.items())
    except (KeyError, ValueError):
        return False


def _lonlat_to_xy(lon: float, lat: float) -> tuple[float, float]:
    """Convert WGS84 coordinates to DWD stereographic."""

    phi = math.radians(lat)
    lam = math.radians(lon - _RS_LON_0)

    sin_phi = math.sin(phi)

    t = (
        math.tan(
            math.pi / 4 - phi / 2
        )
        /
        (
            (
                1 - _RS_E * sin_phi
            )
            /
            (
                1 + _RS_E * sin_phi
            )
        ) ** (_RS_E / 2)
    )

    rho = (
        _RS_A
        * _RS_M_C
        * t
        / _RS_T_C
    )

    return (
        rho * math.sin(lam) + _PROJ_X0,
        -rho * math.cos(lam) + _PROJ_Y0
    )


def get_dwd_grid_cell(
    latitude: float,
    longitude: float,
) -> tuple[int, int]:
    """Return the DWD raster cell for WGS84 coordinates."""

    if not (
        -90.0 <= latitude <= 90.0
        and -180.0 <= longitude <= 180.0
    ):
        raise ValueError("Invalid WGS84 coordinates")

    x_pt, y_pt = _lonlat_to_xy(longitude, latitude)

    # The DWD grid has its upper-left outer corner at (-500, 500) m.
    # Select the containing pixel, not the nearest outer grid corner.
    col = math.floor((x_pt + GRID_SIZE / 2) / GRID_SIZE)
    row = math.floor((GRID_SIZE / 2 - y_pt) / GRID_SIZE)

    if (
        row < 0
        or row >= _GRID_ROWS
        or col < 0
        or col >= _GRID_COLS
    ):
        raise ValueError(
            "Coordinates outside DWD grid: "
            f"lat={latitude}, lon={longitude}"
        )

    return (
        row,
        col,
    )

