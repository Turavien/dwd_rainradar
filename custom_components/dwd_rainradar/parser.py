"""Parser for DWD HDF5 files."""

from __future__ import annotations

from datetime import (
    UTC,
    datetime,
    timedelta,
)

from io import BytesIO
from math import isclose, isfinite
from typing import Protocol

import numpy as np

import h5py

from .models import ParsedValue
from .products import HYMEC, HYMEC_UNDETECT, PRECIPITATION_TYPES, RW, Product
from .radar.dwd_projection import GRID_SHAPE, GRID_SIZE, LL_LAT, LL_LON, matches_projection


class _Attributes(Protocol):
    def __getitem__(self, key: str, /) -> object: ...


def _number(value: object) -> float:
    if not isinstance(value, (int, float, np.integer, np.floating)):
        raise ValueError("Expected a numeric DWD attribute or pixel.")
    numeric = float(value)
    if not isfinite(numeric):
        raise ValueError("Non-finite DWD numeric value.")
    return numeric


def _text_attribute(
    value: object,
) -> str:
    """Return one HDF5 text attribute as a string."""

    if isinstance(
        value,
        bytes,
    ):
        return value.decode()

    if isinstance(
        value,
        str,
    ):
        return value

    raise ValueError(
        "Unsupported DWD HDF5 text attribute."
    )


class Parser:
    """Read values from DWD HDF5 files."""

    def read(
        self,
        data: bytes,
        grid_cell: tuple[int, int],
    ) -> tuple[ParsedValue, ...]:
        """Read one precipitation value from a DWD HDF5 file."""

        return (
            self.read_cells(
                data,
                (grid_cell,),
            )[grid_cell],
        )

    def read_cells(
        self,
        data: bytes,
        grid_cells: tuple[tuple[int, int], ...],
        *,
        expected: Product | None = None,
    ) -> dict[tuple[int, int], ParsedValue]:
        """Open one frame and share its metadata and chunk cache across cells."""

        # h5py supports file-like objects. h5py-stubs 0.1.2 only declares paths.
        with h5py.File(BytesIO(data), "r") as hdf5:  # type: ignore[arg-type]
            try:
                raster = hdf5["dataset1/data1/data"]
                if not isinstance(raster, h5py.Dataset) or raster.shape is None:
                    raise ValueError("Expected a DWD raster dataset.")
                attrs = hdf5["dataset1/data1/what"].attrs
                product = hdf5["what"].attrs
                interval = hdf5["dataset1/what"].attrs
                timestamp = _timestamp(product, "")
                start = _timestamp(interval, "start")
                end = _timestamp(interval, "end")
                nodata = _number(attrs["nodata"])
                undetect = _number(attrs["undetect"])
                if expected is not None:
                    _validate_frame(hdf5, raster.shape, expected, timestamp, start, end)
                gain = _number(attrs["gain"])
                offset = _number(attrs["offset"])
                if gain <= 0 or nodata == undetect or (expected == HYMEC and (gain, offset) != (1, 0)):
                    raise ValueError("Invalid DWD scaling or missing-value markers.")
            except KeyError as err:
                raise ValueError("Unsupported DWD HDF5 structure.") from err

            values: dict[tuple[int, int], ParsedValue] = {}
            for cell in grid_cells:
                raw = _number(raster[cell])
                value: float | None
                if raw == nodata:
                    value = None
                elif expected == HYMEC:
                    if raw == undetect:
                        value = HYMEC_UNDETECT
                    else:
                        value = raw if raw in PRECIPITATION_TYPES and raw != HYMEC_UNDETECT else None
                elif raw == undetect:
                    value = 0.0
                else:
                    value = max(raw * gain + offset, 0.0)
                values[cell] = ParsedValue(timestamp, start, end, value)
            return values


def _timestamp(attrs: _Attributes, prefix: str) -> datetime:
    """Read an ODIM date/time pair as UTC."""
    date = _text_attribute(attrs[f"{prefix}date"])
    time = _text_attribute(attrs[f"{prefix}time"])
    return datetime.strptime(date + time, "%Y%m%d%H%M%S").replace(tzinfo=UTC)

def _validate_frame(
    file: h5py.File, shape: tuple[int, ...], expected: Product,
    timestamp: datetime, start: datetime, end: datetime,
) -> None:
    """Check ODIM identity, georeferencing and the interval used for calculations."""
    header = file["dataset1/what"].attrs
    quantity = "CLASS" if expected == HYMEC else "ACRR"
    name = "HymecNG_top_view" if expected == HYMEC else f"{expected.key.upper()}_top_view"
    if expected == RW:
        name = "RW"
    if _text_attribute(file["dataset1/data1/what"].attrs["quantity"]) != quantity:
        raise ValueError(f"Expected a {quantity} raster for {expected.key}.")
    if _text_attribute(header["prodname"]) != name or _text_attribute(file["what"].attrs["object"]) != "COMP":
        raise ValueError(f"Unexpected ODIM product for {expected.key}.")

    where = file["where"].attrs
    if (shape != GRID_SHAPE or (_number(where["ysize"]), _number(where["xsize"])) != shape
            or (_number(where["xscale"]), _number(where["yscale"])) != (GRID_SIZE, GRID_SIZE)
            or not matches_projection(_text_attribute(where["projdef"]))
            or not isclose(_number(where["LL_lat"]), LL_LAT, abs_tol=1e-5)
            or not isclose(_number(where["LL_lon"]), LL_LON, abs_tol=1e-5)):
        raise ValueError("Unsupported DWD grid.")

    if expected == HYMEC:
        valid = start == end == timestamp
    else:
        valid = end - start == expected.interval and (
            end == timestamp if expected == RW else timestamp <= end <= timestamp + timedelta(hours=2)
        )
    if not valid:
        raise ValueError(f"Invalid time interval for {expected.key}.")
