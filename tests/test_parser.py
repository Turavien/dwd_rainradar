"""Test DWD Rain Radar HDF5 parser."""

from datetime import (
    UTC,
    datetime,
)
from io import BytesIO
from unittest.mock import MagicMock, PropertyMock, patch

import h5py
import numpy as np
import pytest

from custom_components.dwd_rainradar.parser import Parser, _validate_raster
from custom_components.dwd_rainradar.products import RW


TIMESTAMP = datetime(
    2026,
    8,
    29,
    10,
    0,
    tzinfo=UTC,
)

VALID_FROM = datetime(
    2026,
    8,
    29,
    10,
    0,
    tzinfo=UTC,
)

VALID_UNTIL = datetime(
    2026,
    8,
    29,
    10,
    5,
    tzinfo=UTC,
)


def _build_hdf5(
    values: list[list[int]],
    *,
    gain: float = 0.1,
    offset: float = -0.2,
    nodata: int = 65535,
    undetect: int = 0,
    text_attributes_as_bytes: bool = True,
    date_attribute: object | None = None,
) -> bytes:
    """Build a minimal DWD-like HDF5 file."""

    def text_attribute(
        value: str,
    ) -> object:
        """Build one HDF5 text attribute."""

        if text_attributes_as_bytes:
            return np.bytes_(
                value
            )

        return value

    buffer = BytesIO()

    with h5py.File(
        buffer,
        "w",
    ) as hdf5:

        product_what = hdf5.create_group(
            "what",
        )

        product_what.attrs[
            "date"
        ] = (
            date_attribute
            if date_attribute is not None
            else text_attribute(
                "20260829"
            )
        )

        product_what.attrs[
            "time"
        ] = text_attribute(
            "100000"
        )

        dataset = hdf5.create_group(
            "dataset1",
        )

        interval_what = dataset.create_group(
            "what",
        )

        interval_what.attrs[
            "startdate"
        ] = text_attribute(
            "20260829"
        )

        interval_what.attrs[
            "starttime"
        ] = text_attribute(
            "100000"
        )

        interval_what.attrs[
            "enddate"
        ] = text_attribute(
            "20260829"
        )

        interval_what.attrs[
            "endtime"
        ] = text_attribute(
            "100500"
        )

        data_group = dataset.create_group(
            "data1",
        )

        data_group.create_dataset(
            "data",
            data=values,
        )

        data_what = data_group.create_group(
            "what",
        )

        data_what.attrs[
            "gain"
        ] = gain

        data_what.attrs[
            "offset"
        ] = offset

        data_what.attrs[
            "nodata"
        ] = nodata

        data_what.attrs[
            "undetect"
        ] = undetect

    return buffer.getvalue()


def _build_unsupported_hdf5() -> bytes:
    """Build an HDF5 file without the expected DWD structure."""

    buffer = BytesIO()

    with h5py.File(
        buffer,
        "w",
    ) as hdf5:

        hdf5.create_group(
            "what",
        )

    return buffer.getvalue()


def test_read_cells_decodes_values_and_metadata() -> None:
    """Test normal, undetect, nodata and clamped HDF5 values."""

    parser = Parser()

    values = parser.read_cells(
        _build_hdf5(
            [
                [5, 0],
                [65535, 1],
            ],
        ),
        (
            (0, 0),
            (0, 1),
            (1, 0),
            (1, 1),
        ),
    )

    assert values[
        (0, 0)
    ].value == pytest.approx(
        0.3,
    )

    assert values[
        (0, 1)
    ].value == 0.0

    assert values[
        (1, 0)
    ].value is None

    assert values[
        (1, 1)
    ].value == 0.0

    for value in values.values():

        assert value.timestamp == TIMESTAMP
        assert value.valid_from == VALID_FROM
        assert value.valid_until == VALID_UNTIL


def test_read_returns_single_value_tuple() -> None:
    """Test the single-cell parser wrapper."""

    parser = Parser()

    values = parser.read(
        _build_hdf5(
            [
                [7],
            ],
            gain=0.5,
            offset=0.0,
        ),
        (0, 0),
    )

    assert len(
        values
    ) == 1

    assert values[
        0
    ].value == pytest.approx(
        3.5,
    )


def test_read_cells_accepts_string_attributes() -> None:
    """Test HDF5 text attributes already decoded by h5py."""

    parser = Parser()

    values = parser.read_cells(
        _build_hdf5(
            [
                [5],
            ],
            text_attributes_as_bytes=False,
        ),
        (
            (0, 0),
        ),
    )

    assert values[
        (0, 0)
    ].timestamp == TIMESTAMP

    assert values[
        (0, 0)
    ].valid_from == VALID_FROM

    assert values[
        (0, 0)
    ].valid_until == VALID_UNTIL


def test_read_cells_rejects_unsupported_text_attribute() -> None:
    """Test malformed HDF5 text attributes are rejected."""

    parser = Parser()

    with pytest.raises(
        ValueError,
        match="Unsupported DWD HDF5 text attribute",
    ):

        parser.read_cells(
            _build_hdf5(
                [
                    [5],
                ],
                date_attribute=20260829,
            ),
            (
                (0, 0),
            ),
        )


def test_read_cells_rejects_unsupported_structure() -> None:
    """Test malformed DWD HDF5 structures are rejected clearly."""

    parser = Parser()

    with pytest.raises(
        ValueError,
        match="Unsupported DWD HDF5 structure",
    ):

        parser.read_cells(
            _build_unsupported_hdf5(),
            (
                (0, 0),
            ),
        )


def test_rejects_oversized_hdf5(monkeypatch):
    """Reject an oversized file before opening it."""
    monkeypatch.setattr("custom_components.dwd_rainradar.parser.MAX_HDF5_BYTES", 8)
    with pytest.raises(ValueError, match="HDF5 file exceeds size limit"):
        Parser().read(b"123456789", (0, 0))


@pytest.mark.parametrize("data", [b"", b"not hdf5", b"prefix" + b"\x89HDF\r\n\x1a\n"])
def test_rejects_invalid_hdf5_signature(data):
    with pytest.raises(ValueError, match="HDF5 signature"):
        Parser().read(data, (0, 0))


@pytest.mark.parametrize("path", [
    "dataset1", "dataset1/data1", "dataset1/data1/data",
    "dataset1/data1/what", "dataset1/what", "what", "where",
])
@pytest.mark.parametrize("external", [False, True])
def test_rejects_noninternal_links(path, external):
    """Inspect every path component before resolving the linked object."""
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        if path != "where":
            del file[path]
        if external:
            file[path] = h5py.ExternalLink("must-not-be-opened.h5", "/target")
        else:
            file[path] = h5py.SoftLink("/target")
    with pytest.raises(ValueError, match="Unsupported DWD HDF5 link"):
        Parser().read_cells(buffer.getvalue(), ((0, 0),), expected=RW)


def test_rejects_group_replaced_with_dataset():
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["dataset1/what"]
        file.create_dataset("dataset1/what", data=1)
    with pytest.raises(ValueError, match="expected a group"):
        Parser().read(buffer.getvalue(), (0, 0))


@pytest.mark.parametrize("kind", ["group", "null"])
def test_rejects_invalid_raster_object(kind):
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["dataset1/data1/data"]
        if kind == "group":
            file.create_group("dataset1/data1/data")
        else:
            file.create_dataset("dataset1/data1/data", dtype="u1")
    with pytest.raises(ValueError, match="raster dataset"):
        Parser().read(buffer.getvalue(), (0, 0))


@pytest.mark.parametrize("dtype", ["S8", "c8", "bool", h5py.enum_dtype({"rain": 1}, basetype="u1")],
                         ids=["string", "complex", "boolean", "enum"])
def test_rejects_unsupported_raster_dtype(dtype):
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["dataset1/data1/data"]
        file.create_dataset("dataset1/data1/data", (1, 1), dtype=dtype)
    with pytest.raises(ValueError, match="raster data type"):
        Parser().read(buffer.getvalue(), (0, 0))


@pytest.mark.parametrize("shape", [(), (2,), (0, 1), (1, 1, 1)])
def test_rejects_invalid_raster_dimensions(shape):
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["dataset1/data1/data"]
        file.create_dataset("dataset1/data1/data", shape, dtype="u1")
    with pytest.raises(ValueError, match="raster dimensions"):
        Parser().read(buffer.getvalue(), (0, 0))


def test_rejects_oversized_unallocated_raster():
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["dataset1/data1/data"]
        file.create_dataset("dataset1/data1/data", (3000, 3000), dtype="u4")
    with pytest.raises(ValueError, match="raster exceeds uncompressed size limit"):
        Parser().read(buffer.getvalue(), (0, 0))


def test_rejects_oversized_chunk():
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["dataset1/data1/data"]
        file.create_dataset(
            "dataset1/data1/data", (1, 1), maxshape=(3000, 3000),
            chunks=(3000, 3000), dtype="u4",
        )
    with pytest.raises(ValueError, match="chunk exceeds uncompressed size limit"):
        Parser().read(buffer.getvalue(), (0, 0))


def test_rejects_external_raster_storage():
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["dataset1/data1/data"]
        file.create_dataset("dataset1/data1/data", (1, 1), dtype="u1",
                            external=[("must-not-be-opened.raw", 0, 1)])
    with pytest.raises(ValueError, match="external raster storage"):
        Parser().read(buffer.getvalue(), (0, 0))


@pytest.mark.parametrize("dynamic", [False, True], ids=["fixed", "unlimited"])
def test_rejects_virtual_raster(dynamic):
    """Reject a virtual dataset before a shape or dtype query."""
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["dataset1/data1/data"]
        if dynamic:
            layout = h5py.VirtualLayout(
                shape=(1, 1), maxshape=(None, 1), dtype="u1",
            )
            source = h5py.VirtualSource(
                "must-not-be-opened.h5", "data",
                shape=(1, 1), maxshape=(None, 1),
            )
            layout[:h5py.h5s.UNLIMITED, :] = source[:h5py.h5s.UNLIMITED, :]
        else:
            layout = h5py.VirtualLayout(shape=(1, 1), dtype="u1")
            layout[:] = h5py.VirtualSource(
                "must-not-be-opened.h5", "data", shape=(1, 1),
            )
        file.create_virtual_dataset("dataset1/data1/data", layout)

    with (
        patch.object(h5py.Dataset, "shape", new_callable=PropertyMock,
                     side_effect=AssertionError("Unexpected shape access")) as shape,
        patch.object(h5py.Dataset, "dtype", new_callable=PropertyMock,
                     side_effect=AssertionError("Unexpected dtype access")) as dtype,
    ):
        with pytest.raises(ValueError, match="virtual raster dataset"):
            Parser().read(buffer.getvalue(), (0, 0))
        shape.assert_not_called()
        dtype.assert_not_called()


@pytest.mark.parametrize(("options", "message"), [
    ({"shuffle": True}, "raster filter"),
    ({"fletcher32": True}, "raster filter"),
    ({"compression": "gzip", "shuffle": True}, "raster filter pipeline"),
    ({"compression": 32099, "allow_unknown_filter": True}, "raster filter"),
], ids=["shuffle", "checksum", "pipeline", "unknown-filter"])
def test_rejects_unneeded_filters(options, message):
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["dataset1/data1/data"]
        file.create_dataset("dataset1/data1/data", (1, 1), dtype="u1", **options)
    with pytest.raises(ValueError, match=message):
        Parser().read(buffer.getvalue(), (0, 0))


@pytest.mark.parametrize("level", [0, 4, 6, 9])
def test_accepts_deflate_levels(level):
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["dataset1/data1/data"]
        file.create_dataset("dataset1/data1/data", data=np.array([[5]], dtype="u4"),
                            compression="gzip", compression_opts=level)
    assert Parser().read(buffer.getvalue(), (0, 0))[0].value == pytest.approx(0.3)


def test_rejects_missing_required_attribute():
    buffer = BytesIO(_build_hdf5([[5]]))
    with h5py.File(buffer, "r+") as file:
        del file["what"].attrs["date"]
    with pytest.raises(ValueError, match="Unsupported DWD HDF5 structure"):
        Parser().read(buffer.getvalue(), (0, 0))


@pytest.mark.parametrize("options", [(), (10,)])
def test_rejects_invalid_deflate_options(options):
    """Simulate a corrupt filter descriptor without using a native decoder."""
    raster = MagicMock(spec=h5py.Dataset)
    raster.dtype = np.dtype("u4")
    properties = raster.id.get_create_plist.return_value
    properties.get_external_count.return_value = 0
    properties.get_nfilters.return_value = 1
    properties.get_filter.return_value = (h5py.h5z.FILTER_DEFLATE, 1, options, b"deflate")
    with pytest.raises(ValueError, match="Unsupported DWD Deflate options"):
        _validate_raster(raster, (1, 1))
    properties.close.assert_called_once()
