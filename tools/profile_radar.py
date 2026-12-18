"""Profile full DWD publications offline, in a fresh Linux process for each sample."""

import argparse
import asyncio
import gzip
import json
from pathlib import Path
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]


def peak_rss_kib() -> int:
    """Read this Linux process image's peak RSS, excluding its parent launcher."""
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1])
    raise RuntimeError("Linux VmHWM is unavailable")


async def sample(product_key: str, count: int, config_dir: str, fixtures: Path) -> dict[str, float]:
    from homeassistant.core import HomeAssistant

    from custom_components.dwd_rainradar.decoder import Decoder
    from custom_components.dwd_rainradar.models import FetchResult
    from custom_components.dwd_rainradar.products import HYMEC, RS, RV, RW

    product = {p.key: p for p in (RW, RS, RV, HYMEC)}[product_key]
    suffix = "tar" if product in (RV, RS) else "h5"
    payload = gzip.decompress((fixtures / f"{product_key}.{suffix}.gz").read_bytes())
    result = FetchResult(product, True, None, data=payload)
    cells = tuple(((200 + n * 83) % 1200, (180 + n * 61) % 1100) for n in range(count))
    hass = HomeAssistant(config_dir)
    decoder = Decoder(hass)
    await hass.async_add_executor_job(lambda: None)
    baseline = peak_rss_kib()
    start = perf_counter()
    decoded = await decoder.async_decode_cells(result, cells)
    duration = (perf_counter() - start) * 1000
    peak = peak_rss_kib()
    if len(decoded) != count:
        raise ValueError("Incomplete radar sample")

    # Trace a separate pass so tracing overhead stays out of the latency measurement.
    tracemalloc.start()
    await decoder.async_decode_cells(result, cells)
    _, python_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {"decode_ms": duration, "python_peak_mib": python_peak / 2**20,
            "process_peak_mib": peak / 1024, "process_peak_growth_mib": (peak - baseline) / 1024}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", choices=["rw", "rs", "rv", "hymecng"])
    parser.add_argument("--cells", type=int, choices=(1, 13), default=13)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--fixtures", type=Path, default=ROOT / "tests" / "fixtures" / "dwd",
                        help="Directory containing the four gzip-compressed DWD products")
    args = parser.parse_args()
    fixtures = args.fixtures.resolve()
    if args.sample:
        with TemporaryDirectory() as config_dir:
            print(json.dumps(asyncio.run(sample(args.sample, args.cells, config_dir, fixtures))))
        return
    if args.repetitions < 1:
        parser.error("--repetitions must be positive")
    for key in ("rw", "rs", "rv", "hymecng"):
        rows = [json.loads(subprocess.check_output(  # noqa: S603 - Fixed interpreter and module, no shell.
            [sys.executable, "-m", "tools.profile_radar", "--sample", key, "--cells", str(args.cells), "--fixtures", str(fixtures)], cwd=ROOT,
        )) for _ in range(args.repetitions)]
        print(json.dumps({"product": key, "cells": args.cells, "samples": len(rows),
                          **{k: round(statistics.median(row[k] for row in rows), 3) for k in rows[0]}}), flush=True)


if __name__ == "__main__":
    main()
