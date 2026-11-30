"""Decoder for DWD product files."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from tarfile import TarError

from homeassistant.core import HomeAssistant

from .extractor import Extractor
from .metrics import Metrics
from .models import (
    DecodedProduct,
    FetchResult,
    ParsedValue,
)
from .parser import Parser
from .products import FileType, RUN_CLOCK_TOLERANCE


PRODUCT_FILE_ERRORS = (OSError, EOFError, TarError, ValueError, IndexError, RuntimeError, TypeError)


class Decoder:
    """Decode downloaded DWD product files."""

    def __init__(
        self,
        hass: HomeAssistant,
        metrics: Metrics | None = None,
    ) -> None:
        """Initialize decoder."""

        self._metrics = metrics if metrics is not None else Metrics()
        self._hass = hass

        self._extractor = Extractor()
        self._parser = Parser()

    async def async_decode(
        self,
        result: FetchResult,
        grid_cell: tuple[int, int],
    ) -> DecodedProduct:
        """Decode one product outside the Home Assistant event loop."""

        return await self._hass.async_add_executor_job(
            self.decode,
            result,
            grid_cell,
        )

    async def async_decode_cells(
        self,
        result: FetchResult,
        grid_cells: tuple[
            tuple[int, int],
            ...
        ],
    ) -> dict[
        tuple[int, int],
        DecodedProduct,
    ]:
        """Decode multiple grid cells outside the Home Assistant event loop."""

        with self._metrics.measure(f"{result.product.key}.decode") as operation:
            if result.data is not None:
                operation.last_payload_bytes = len(result.data)
            return await self._hass.async_add_executor_job(self.decode_cells, result, grid_cells)

    def decode(
        self,
        result: FetchResult,
        grid_cell: tuple[int, int],
    ) -> DecodedProduct:
        """Decode one DWD product for one grid cell."""

        return self.decode_cells(result, (grid_cell,))[grid_cell]

    def decode_cells(
        self,
        result: FetchResult,
        grid_cells: tuple[tuple[int, int], ...],
    ) -> dict[tuple[int, int], DecodedProduct]:
        """Decode all requested cells during one pass through the product."""
        if result.data is None:
            raise ValueError("FetchResult contains no data.")
        frames: Iterable[bytes]
        if result.product.file_type is FileType.TAR:
            frames = self._extractor.iter_frames(result.data)
        elif result.product.file_type is FileType.HDF5:
            frames = (result.data,)
        else:
            raise ValueError(f"Unsupported file type: {result.product.file_type}")

        series: dict[tuple[int, int], list[ParsedValue]] = {}
        for frame in frames:
            values = self._parser.read_cells(
                frame, grid_cells, expected=result.product,
            )
            for cell, value in values.items():
                series.setdefault(cell, []).append(value)

        if not series:
            raise ValueError(f"{result.product.key} contains no values.")

        decoded = {
            cell: DecodedProduct(
                product=result.product,
                metadata=result.metadata,
                values=tuple(sorted(values, key=lambda value: value.valid_from)),
            )
            for cell, values in series.items()
        }
        first_series = next(iter(decoded.values())).values
        run = first_series[0].timestamp
        starts = {value.valid_from for value in first_series}
        if len(starts) != len(first_series) or any(value.timestamp != run for value in first_series):
            raise ValueError("DWD archive contains mixed runs or duplicate intervals.")
        if result.timestamp is not None and result.timestamp != run:
            raise ValueError("DWD run differs from the requested timestamp.")
        if run > datetime.now(UTC) + RUN_CLOCK_TOLERANCE:
            raise ValueError("DWD analysis timestamp is in the future.")
        if not result.downloaded:
            # Archived filenames record both ends to the minute.
            for archived, actual in (
                (result.valid_from, first_series[0].valid_from),
                (result.valid_until, first_series[-1].valid_until),
            ):
                if archived is not None and archived.replace(second=0, microsecond=0) != actual.replace(second=0, microsecond=0):
                    raise ValueError("DWD interval differs from the archive filename.")
        result.timestamp = run
        result.valid_from = first_series[0].valid_from
        result.valid_until = first_series[-1].valid_until
        return decoded
