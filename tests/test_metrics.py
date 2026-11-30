"""Verify that diagnostics record existing operations without publishing private data."""

from unittest.mock import patch

import pytest

from custom_components.dwd_rainradar.metrics import Metrics


def test_metrics_keep_last_measurement_and_errors_after_recovery():
    metrics = Metrics()
    with patch("custom_components.dwd_rainradar.metrics.perf_counter", side_effect=[1, 1.125, 2, 2.05]):
        with pytest.raises(OSError), metrics.measure("rv.download"):
            raise OSError("sensitive local path")
        with metrics.measure("rv.download") as operation:
            operation.last_payload_bytes = 42

    stats = metrics.snapshot()["rv.download"]
    assert stats["calls"] == 2 and stats["errors"] == 1
    assert stats["last_ms"] == 50 and stats["max_ms"] == 125
    assert stats["last_error_type"] == "OSError" and stats["last_error_at"]
    assert stats["last_payload_bytes"] == 42
    assert "sensitive" not in str(stats)
