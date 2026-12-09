"""Test DWD Rain Radar decoder execution."""

from dataclasses import replace
from datetime import (
    UTC,
    datetime,
    timedelta,
)
from unittest.mock import MagicMock

import pytest

from homeassistant.core import HomeAssistant

from custom_components.dwd_rainradar.decoder import Decoder
from custom_components.dwd_rainradar.models import (
    DecodedProduct,
    FetchResult,
    ParsedValue,
    ProductMetadata,
)
from custom_components.dwd_rainradar.products import (
    RV,
    RW,
)


GRID_CELL = (416, 784)

GRID_CELLS = (
    GRID_CELL,
    (417, 784),
)

BASE_TIME = datetime(
    2026,
    8,
    29,
    10,
    0,
    tzinfo=UTC,
)


def _value(
    start_minutes: int,
    end_minutes: int,
    value: float = 1.0,
) -> ParsedValue:
    """Create one parsed value."""

    return ParsedValue(
        timestamp=BASE_TIME,
        valid_from=(
            BASE_TIME
            + timedelta(
                minutes=start_minutes,
            )
        ),
        valid_until=(
            BASE_TIME
            + timedelta(
                minutes=end_minutes,
            )
        ),
        value=value,
    )


async def test_async_decode_uses_executor(
    hass: HomeAssistant,
) -> None:
    """Test single-cell decoding is executed outside the event loop."""

    decoder = Decoder(
        hass,
    )

    result = FetchResult(
        product=RV,
        downloaded=True,
        timestamp=None,
        data=b"test",
        metadata=ProductMetadata(),
    )

    expected = MagicMock(
        spec=DecodedProduct,
    )

    decoder.decode = MagicMock(
        return_value=expected,
    )

    decoded = await decoder.async_decode(
        result,
        GRID_CELL,
    )

    assert decoded is expected

    decoder.decode.assert_called_once_with(
        result,
        GRID_CELL,
    )


async def test_async_decode_cells_uses_executor(
    hass: HomeAssistant,
) -> None:
    """Test multi-cell decoding is executed outside the event loop."""

    decoder = Decoder(
        hass,
    )

    result = FetchResult(
        product=RW,
        downloaded=True,
        timestamp=None,
        data=b"test",
        metadata=ProductMetadata(),
    )

    expected = {
        grid_cell: MagicMock(
            spec=DecodedProduct,
        )
        for grid_cell in GRID_CELLS
    }

    decoder.decode_cells = MagicMock(
        return_value=expected,
    )

    decoded = await decoder.async_decode_cells(
        result,
        GRID_CELLS,
    )

    assert decoded is expected

    decoder.decode_cells.assert_called_once_with(
        result,
        GRID_CELLS,
    )


def test_decode_hdf5_sets_product_interval() -> None:
    """Test single-cell HDF5 decoding builds product metadata."""

    decoder = Decoder(
        MagicMock(),
    )

    parsed = _value(
        0,
        5,
    )

    decoder._parser.read_cells = MagicMock(
        return_value={GRID_CELL: parsed},
    )

    result = FetchResult(
        product=RW,
        downloaded=True,
        timestamp=None,
        data=b"hdf5",
        metadata=ProductMetadata(
            etag="test-etag",
        ),
    )

    decoded = decoder.decode(
        result,
        GRID_CELL,
    )

    assert decoded.product is RW
    assert decoded.metadata == result.metadata

    assert decoded.values == (
        parsed,
    )

    assert result.timestamp == BASE_TIME
    assert result.valid_from == parsed.valid_from
    assert result.valid_until == parsed.valid_until


def test_decode_hdf5_rejects_empty_values() -> None:
    """Test empty HDF5 products are rejected."""

    decoder = Decoder(
        MagicMock(),
    )

    decoder._parser.read_cells = MagicMock(
        return_value={},
    )

    with pytest.raises(
        ValueError,
        match="rw contains no values",
    ):

        decoder.decode(
            FetchResult(
                product=RW,
                downloaded=True,
                timestamp=None,
                data=b"hdf5",
            ),
            GRID_CELL,
        )


def test_decode_tar_sorts_values_and_uses_full_interval() -> None:
    """Test TAR products are ordered by validity and span all forecasts."""

    decoder = Decoder(
        MagicMock(),
    )

    earlier = _value(
        0,
        5,
        1.0,
    )

    later = _value(
        5,
        10,
        2.0,
    )

    decoder._extractor.iter_frames = MagicMock(
        return_value=(b"later", b"earlier"),
    )

    decoder._parser.read_cells = MagicMock(
        side_effect=lambda data, cells, **kwargs: {
            cell: later if data == b"later" else earlier for cell in cells
        },
    )

    result = FetchResult(
        product=RV,
        downloaded=True,
        timestamp=None,
        data=b"tar",
        metadata=ProductMetadata(),
    )

    decoded = decoder.decode(
        result,
        GRID_CELL,
    )

    assert decoded.values == (
        earlier,
        later,
    )

    assert result.timestamp == BASE_TIME
    assert result.valid_from == earlier.valid_from
    assert result.valid_until == later.valid_until


def test_decode_tar_rejects_empty_archive() -> None:
    """Test TAR products without values are rejected."""

    decoder = Decoder(
        MagicMock(),
    )

    decoder._extractor.iter_frames = MagicMock(
        return_value=(),
    )

    with pytest.raises(
        ValueError,
        match="rv contains no values",
    ):

        decoder.decode(
            FetchResult(
                product=RV,
                downloaded=True,
                timestamp=None,
                data=b"tar",
            ),
            GRID_CELL,
        )


def test_decode_rejects_missing_data() -> None:
    """Test decoding without downloaded bytes is rejected."""

    decoder = Decoder(
        MagicMock(),
    )

    with pytest.raises(
        ValueError,
        match="FetchResult contains no data",
    ):

        decoder.decode(
            FetchResult(
                product=RW,
                downloaded=False,
                timestamp=None,
                data=None,
            ),
            GRID_CELL,
        )


def test_decode_rejects_unsupported_file_type() -> None:
    """Test unsupported product file types are rejected."""

    decoder = Decoder(
        MagicMock(),
    )

    unsupported = replace(
        RW,
        file_type="unsupported",
    )

    with pytest.raises(
        ValueError,
        match="Unsupported file type",
    ):

        decoder.decode(
            FetchResult(
                product=unsupported,
                downloaded=True,
                timestamp=None,
                data=b"test",
            ),
            GRID_CELL,
        )


def test_decode_cells_hdf5_sets_interval_for_all_cells() -> None:
    """Test multi-cell HDF5 decoding builds one product per grid cell."""

    decoder = Decoder(
        MagicMock(),
    )

    first = _value(
        0,
        5,
        1.0,
    )

    second = _value(
        0,
        5,
        2.0,
    )

    decoder._parser.read_cells = MagicMock(
        return_value={
            GRID_CELLS[0]: first,
            GRID_CELLS[1]: second,
        },
    )

    result = FetchResult(
        product=RW,
        downloaded=True,
        timestamp=None,
        data=b"hdf5",
        metadata=ProductMetadata(),
    )

    decoded = decoder.decode_cells(
        result,
        GRID_CELLS,
    )

    assert decoded[
        GRID_CELLS[0]
    ].values == (
        first,
    )

    assert decoded[
        GRID_CELLS[1]
    ].values == (
        second,
    )

    assert result.timestamp == BASE_TIME
    assert result.valid_from == first.valid_from
    assert result.valid_until == first.valid_until


def test_decode_cells_rejects_missing_data() -> None:
    """Test multi-cell decoding requires downloaded bytes."""

    decoder = Decoder(
        MagicMock(),
    )

    with pytest.raises(
        ValueError,
        match="FetchResult contains no data",
    ):

        decoder.decode_cells(
            FetchResult(
                product=RW,
                downloaded=False,
                timestamp=None,
                data=None,
            ),
            GRID_CELLS,
        )


def test_decode_cells_tar_opens_each_member_once() -> None:
    """Both stations receive every forecast from a single archive pass."""
    decoder = Decoder(MagicMock())
    decoder._extractor.iter_frames = MagicMock(return_value=(b"a", b"b"))
    decoder._parser.read_cells = MagicMock(side_effect=[
        {cell: _value(5, 10, i + 1) for i, cell in enumerate(GRID_CELLS)},
        {cell: _value(0, 5, i + 3) for i, cell in enumerate(GRID_CELLS)},
    ])
    result = FetchResult(RV, True, None, data=b"test")
    decoded = decoder.decode_cells(result, GRID_CELLS)
    assert [[v.value for v in decoded[c].values] for c in GRID_CELLS] == [[3, 1], [4, 2]]
    decoder._extractor.iter_frames.assert_called_once_with(b"test")
    assert decoder._parser.read_cells.call_count == 2


def test_decode_cells_rejects_empty_values() -> None:
    """Test empty multi-cell HDF5 products are rejected."""

    decoder = Decoder(
        MagicMock(),
    )

    decoder._parser.read_cells = MagicMock(
        return_value={},
    )

    with pytest.raises(
        ValueError,
        match="rw contains no values",
    ):

        decoder.decode_cells(
            FetchResult(
                product=RW,
                downloaded=True,
                timestamp=None,
                data=b"hdf5",
            ),
            GRID_CELLS,
        )


async def test_async_decode_cells_rejects_missing_payload(hass: HomeAssistant) -> None:
    """Missing payloads fail in the executor and are recorded in diagnostics."""
    decoder = Decoder(hass)
    result = FetchResult(product=RW, downloaded=False, timestamp=None)

    with pytest.raises(ValueError, match="FetchResult contains no data"):
        await decoder.async_decode_cells(result, GRID_CELLS)

    operation = decoder._metrics.snapshot()[f"{RW.key}.decode"]
    assert operation["calls"] == 1
    assert operation["errors"] == 1
    assert operation["last_error_type"] == "ValueError"
    assert operation["last_payload_bytes"] is None
