"""Bounded diagnostics for work already performed by the radar engine."""

from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from time import perf_counter
import logging

from aiohttp import ClientError, ClientResponseError


def error_summary(error: Exception) -> str:
    """Describe an operation failure without exception text, URLs or local paths."""
    name = type(error).__name__
    if isinstance(error, ClientResponseError):
        return f"{name} HTTP {error.status}"
    if isinstance(error, OSError) and error.errno is not None:
        return f"{name} errno={error.errno}"
    return name


def update_failure_level(error: Exception) -> int:
    """Connection loss is informational, while damaged data warrants a warning."""
    if isinstance(error, (ClientError, ConnectionError, TimeoutError)):
        return logging.INFO
    return logging.WARNING


@dataclass(slots=True)
class Failures:
    """Retain counts and the last error class, without paths or request details."""

    errors: int = 0
    last_error_type: str | None = None
    last_error_at: str | None = None

    def record(self, error: Exception) -> None:
        self.errors += 1
        self.last_error_type = type(error).__name__
        self.last_error_at = datetime.now(UTC).isoformat()

    def snapshot(self) -> dict[str, object]:
        return asdict(self)


@dataclass(slots=True)
class Operation(Failures):
    """Aggregate timed calls to one named operation since startup."""

    calls: int = 0
    last_ms: float | None = None
    max_ms: float = 0.0
    last_payload_bytes: int | None = None


class Metrics:
    """Collect a fixed set of product and stage measurements on the event loop."""

    def __init__(self) -> None:
        self._operations: defaultdict[str, Operation] = defaultdict(Operation)

    @contextmanager
    def measure(self, key: str) -> Iterator[Operation]:
        operation = self._operations[key]
        started = perf_counter()
        try:
            yield operation
        except Exception as error:
            operation.record(error)
            raise
        finally:
            operation.calls += 1
            operation.last_ms = round((perf_counter() - started) * 1000, 3)
            operation.max_ms = max(operation.max_ms, operation.last_ms)

    def snapshot(self) -> dict[str, dict[str, object]]:
        return {key: value.snapshot() for key, value in self._operations.items()}


def age_seconds(timestamp: datetime | None) -> int | None:
    """Age at diagnostics export, independent of the last coordinator tick."""
    return int((datetime.now(UTC) - timestamp).total_seconds()) if timestamp is not None else None
