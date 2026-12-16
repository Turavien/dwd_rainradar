"""Parser for DWD HDF5 files."""

from __future__ import annotations

from datetime import (
    UTC,
    datetime,
    timedelta,
)

from io import BytesIO
from math import isclose, isfinite, prod
from sys import float_info
from contextlib import closing

import numpy as np

import h5py

from .const import ROLLING_HOURS
from .limits import MAX_HDF5_BYTES
from .models import ParsedValue
from .products import HYMEC, HYMEC_UNDETECT, PRECIPITATION_TYPES, RW, Product
from .radar.dwd_projection import GRID_SHAPE, GRID_SIZE, LL_LAT, LL_LON, matches_projection


_FORECAST_STEP = timedelta(minutes=5)
_HDF5_SIGNATURE = b"\x89HDF\r\n\x1a\n"

# Keep numerical headroom for the largest rolling sum and the RV mm/h factor.
# This is a representability limit, not a meteorological maximum.
_MAX_SAFE_PRECIPITATION = float_info.max / (2 * max(12, *ROLLING_HOURS))
# Later RW archive retention calculations subtract this duration from the run.
_MIN_ANALYSIS_TIME = datetime.min.replace(tzinfo=UTC) + RW.retention


def _require_hard_link(parent: h5py.Group, name: str) -> None:
    """Check a single path component without following a soft or external link."""
    link = parent.get(name, getlink=True)
    if link is None:
        raise ValueError("Unsupported DWD HDF5 structure.")
    if not isinstance(link, h5py.HardLink):
        raise ValueError("Unsupported DWD HDF5 link.")


def _internal_group(parent: h5py.Group, name: str) -> h5py.Group:
    """Return a group reached only through a checked internal hard link."""
    _require_hard_link(parent, name)
    group = parent[name]
    if not isinstance(group, h5py.Group):
        raise ValueError("Unsupported DWD HDF5 structure: expected a group.")
    return group


def _validate_raster(raster: h5py.Dataset, shape: tuple[int, ...]) -> None:
    """Reject unsafe raster storage before requesting pixel data."""
    dtype = raster.dtype
    if dtype.kind not in ("i", "u", "f") or dtype.itemsize not in (1, 2, 4, 8) or dtype.metadata is not None:
        raise ValueError("Unsupported DWD raster data type.")

    if len(shape) != 2 or any(dimension <= 0 for dimension in shape):
        raise ValueError("Unsupported DWD raster dimensions.")
    if prod(shape) * dtype.itemsize > MAX_HDF5_BYTES:
        raise ValueError("DWD raster exceeds uncompressed size limit.")

    properties = raster.id.get_create_plist()
    try:
        if properties.get_external_count():
            raise ValueError("Unsupported DWD external raster storage.")
        count = properties.get_nfilters()
        if count > 1:
            raise ValueError("Unsupported DWD raster filter pipeline.")
        if count == 1:
            filter_id, _, options, _ = properties.get_filter(0)
            if filter_id != h5py.h5z.FILTER_DEFLATE:
                raise ValueError("Unsupported DWD raster filter.")
            if len(options) != 1 or not 0 <= options[0] <= 9:
                raise ValueError("Unsupported DWD Deflate options.")
    finally:
        properties.close()

    chunks = raster.chunks
    if chunks is not None and prod(chunks) * dtype.itemsize > MAX_HDF5_BYTES:
        raise ValueError("DWD raster chunk exceeds uncompressed size limit.")


_TEXT_ATTRIBUTE_LIMITS = {
    "date": 16,
    "startdate": 16,
    "enddate": 16,
    "time": 16,
    "starttime": 16,
    "endtime": 16,
    "object": 32,
    "quantity": 32,
    "prodname": 64,
    "projdef": 1024,
}


class _Attributes:
    """Validate required ODIM attributes before reading their values."""

    def __init__(self, group: h5py.Group) -> None:
        self._attrs = group.attrs

    def __getitem__(self, key: str, /) -> object:
        with closing(self._attrs.get_id(key)) as attribute:
            with closing(attribute.get_space()) as space:
                if space.get_simple_extent_type() != h5py.h5s.SCALAR:
                    raise ValueError("Expected a scalar DWD HDF5 attribute.")

            with closing(attribute.get_type()) as datatype:
                limit = _TEXT_ATTRIBUTE_LIMITS.get(key)
                if limit is not None:
                    if (
                        not isinstance(datatype, h5py.h5t.TypeStringID)
                        or datatype.is_variable_str()
                        or not 1 <= datatype.get_size() <= limit
                    ):
                        raise ValueError("Unsupported DWD HDF5 text attribute.")
                elif (
                    not isinstance(datatype, (h5py.h5t.TypeIntegerID, h5py.h5t.TypeFloatID))
                    or datatype.get_size() not in (1, 2, 4, 8)
                ):
                    raise ValueError("Expected a numeric DWD attribute or pixel.")

            value: object = self._attrs[key]
            return value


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

        if len(data) > MAX_HDF5_BYTES:
            raise ValueError("DWD HDF5 file exceeds size limit.")
        if not data.startswith(_HDF5_SIGNATURE):
            raise ValueError("Invalid DWD HDF5 signature.")

        with h5py.File(BytesIO(data), "r") as hdf5:
            try:
                dataset = _internal_group(hdf5, "dataset1")
                data_group = _internal_group(dataset, "data1")
                _require_hard_link(data_group, "data")
                raster = data_group["data"]
                if not isinstance(raster, h5py.Dataset):
                    raise ValueError("Expected a DWD raster dataset.")
                if raster.is_virtual:
                    raise ValueError("Unsupported DWD virtual raster dataset.")
                shape = raster.shape
                if shape is None:
                    raise ValueError("Expected a DWD raster dataset.")
                _validate_raster(raster, shape)
                attrs = _Attributes(_internal_group(data_group, "what"))
                product = _Attributes(_internal_group(hdf5, "what"))
                interval = _Attributes(_internal_group(dataset, "what"))
                timestamp = _timestamp(product, "")
                start = _timestamp(interval, "start")
                end = _timestamp(interval, "end")
                nodata = _number(attrs["nodata"])
                undetect = _number(attrs["undetect"])
                if expected is not None:
                    _validate_frame(
                        shape, expected, timestamp, start, end,
                        attrs=attrs, product=product, header=interval,
                        where=_Attributes(_internal_group(hdf5, "where")),
                    )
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
                    value = max(_number(raw * gain + offset), 0.0)
                    if value > _MAX_SAFE_PRECIPITATION:
                        raise ValueError("DWD precipitation exceeds safe numeric range.")
                values[cell] = ParsedValue(timestamp, start, end, value)
            return values


def _timestamp(attrs: _Attributes, prefix: str) -> datetime:
    """Read an ODIM date/time pair as UTC."""
    date = _text_attribute(attrs[f"{prefix}date"])
    time = _text_attribute(attrs[f"{prefix}time"])
    digits = date + time
    if len(date) != 8 or len(time) != 6 or not digits.isascii() or not digits.isdigit():
        raise ValueError("Invalid ODIM date or time format.")
    return datetime.strptime(digits, "%Y%m%d%H%M%S").replace(tzinfo=UTC)


def _validate_frame(
    shape: tuple[int, ...], expected: Product,
    timestamp: datetime, start: datetime, end: datetime,
    *, attrs: _Attributes, product: _Attributes,
    header: _Attributes, where: _Attributes,
) -> None:
    """Check ODIM identity, georeferencing and the interval used for calculations."""
    quantity = "CLASS" if expected == HYMEC else "ACRR"
    name = "HymecNG_top_view" if expected == HYMEC else f"{expected.key.upper()}_top_view"
    if expected == RW:
        name = "RW"
    if _text_attribute(attrs["quantity"]) != quantity:
        raise ValueError(f"Expected a {quantity} raster for {expected.key}.")
    if _text_attribute(header["prodname"]) != name or _text_attribute(product["object"]) != "COMP":
        raise ValueError(f"Unexpected ODIM product for {expected.key}.")

    if (shape != GRID_SHAPE or (_number(where["ysize"]), _number(where["xsize"])) != shape
            or (_number(where["xscale"]), _number(where["yscale"])) != (GRID_SIZE, GRID_SIZE)
            or not matches_projection(_text_attribute(where["projdef"]))
            or not isclose(_number(where["LL_lat"]), LL_LAT, abs_tol=1e-5)
            or not isclose(_number(where["LL_lon"]), LL_LON, abs_tol=1e-5)):
        raise ValueError("Unsupported DWD grid.")

    if expected == HYMEC:
        valid = start == end == timestamp
    elif expected == RW:
        valid = end == timestamp and end - start == expected.interval
    else:
        # Both forecasts advance in five-minute steps, including the lead-zero frame.
        # RS covers a rolling hour, so only RV intervals must be disjoint.
        lead = end - timestamp
        valid = (
            end - start == expected.interval
            and timedelta(0) <= lead <= timedelta(hours=2)
            and lead % _FORECAST_STEP == timedelta(0)
        )
    if not valid or timestamp < _MIN_ANALYSIS_TIME:
        raise ValueError(f"Invalid time interval for {expected.key}.")
