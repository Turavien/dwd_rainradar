"""Decode frozen, unmodified DWD publications and reject inconsistent metadata."""

from datetime import UTC, datetime, timedelta
import gzip
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock

import h5py
import numpy as np
import pytest

from custom_components.dwd_rainradar.decoder import Decoder
from custom_components.dwd_rainradar.models import DecodedProduct, FetchResult, ParsedValue, ProductMetadata
from custom_components.dwd_rainradar.products import HYMEC, RS, RV, RW
from custom_components.dwd_rainradar.state import State

FIXTURES = Path(__file__).parent / "fixtures" / "dwd"
RUN = datetime(2026, 11, 28, 22, 55, tzinfo=UTC)


@pytest.mark.parametrize(("product", "suffix", "nodata", "dry", "wet", "wet_value"), [
    (RW, "h5", (704, 980), (577, 1050), (186, 228), 0.2),
    (RS, "tar", (615, 85), (602, 357), (201, 238), 0.005),
    (RV, "tar", (614, 1087), (599, 190), (201, 179), 0.009),
    (HYMEC, "h5", (614, 1), (599, 677), (198, 202), 2),
])
def test_original_publication(product, suffix, nodata, dry, wet, wet_value):
    raw = gzip.decompress((FIXTURES / f"{product.key}.{suffix}.gz").read_bytes())
    result = FetchResult(product, True, None, data=raw)
    cells = Decoder(MagicMock()).decode_cells(result, (nodata, dry, wet))
    timestamp = RUN.replace(minute=30) if product == RW else RUN
    assert result.timestamp == timestamp
    forecast = product in (RS, RV)
    assert result.valid_from == (timestamp if product == HYMEC else timestamp - product.interval)
    assert result.valid_until == (timestamp + timedelta(hours=2) if forecast else timestamp)
    assert len(cells[wet].values) == (25 if forecast else 1)
    assert cells[nodata].values[0].value is None
    assert cells[dry].values[0].value == (254 if product == HYMEC else 0)
    assert cells[wet].values[0].value == pytest.approx(wet_value)
    for i, value in enumerate(cells[wet].values):
        assert value.timestamp == timestamp
        assert value.valid_from == result.valid_from + timedelta(minutes=5 * i)


@pytest.mark.parametrize(("group", "key", "replacement", "reason"), [
    ("dataset1/what", "prodname", "RV_top_view", "product"),
    ("dataset1/data1/what", "quantity", "RATE", "ACRR"),
    ("dataset1/data1/what", "gain", 0, "scaling"),
    ("where", "xscale", 500, "grid"),
    ("where", "LL_lat", 51, "grid"),
    ("dataset1/what", "endtime", "223500", "time interval"),
    ("dataset1/data1/what", "gain", float("nan"), "Non-finite"),
])
def test_damaged_original_metadata(group, key, replacement, reason):
    output = BytesIO(gzip.decompress((FIXTURES / "rw.h5.gz").read_bytes()))
    with h5py.File(output, "r+") as handle:
        handle[group].attrs[key] = np.bytes_(replacement) if isinstance(replacement, str) else replacement
    with pytest.raises(ValueError, match=reason):
        Decoder(MagicMock()).decode(FetchResult(RW, True, None, data=output.getvalue()), (0, 0))


@pytest.mark.parametrize(("rv_value", "age", "offset", "expected"), [
    (0.0, 1, 0, "no_precipitation_type"),
    (0.1, 1, 0, "no_precipitation_detected"),
    (None, 1, 0, "no_precipitation_detected"),
    (0.0, 14, 0, "no_precipitation_detected"),
    (0.0, 1, 5, "no_precipitation_detected"),
])
def test_hymec_threshold_depends_on_fresh_current_rv(rv_value, age, offset, expected):
    analysis = ParsedValue(RUN, RUN, RUN, 254)
    start = RUN + timedelta(minutes=offset)
    rv = ParsedValue(RUN - timedelta(minutes=age), start, start + timedelta(minutes=5), rv_value)
    state = State({
        HYMEC.key: DecodedProduct(HYMEC, ProductMetadata(), (analysis,)),
        RV.key: DecodedProduct(RV, ProductMetadata(), (rv,)),
    }, {}, RUN)
    assert state.precipitation_type == expected


@pytest.mark.parametrize(("code", "amount", "age", "offset", "expected"), [
    (0, 0.002, 1, 0, "unclassified"),
    (0, 0.5, 1, 0, "unclassified"),
    (0, 0.0, 1, 0, "no_precipitation"),
    (0, None, 1, 0, "no_precipitation"),
    (0, 0.002, 14, 0, "no_precipitation"),
    (0, 0.002, 1, 5, "no_precipitation"),
    (0, 0.002, 1, -5, "no_precipitation"),
    (254, 0.002, 1, 0, "no_precipitation_detected"),
    (2, 0.002, 1, 0, "drizzle"),
    (None, 0.002, 1, 0, None),
])
def test_hymec_dry_class_with_current_rv(code, amount, age, offset, expected):
    analysis = ParsedValue(RUN, RUN, RUN, code)
    start = RUN + timedelta(minutes=offset)
    rv = ParsedValue(RUN - timedelta(minutes=age), start, start + timedelta(minutes=5), amount)
    state = State({
        HYMEC.key: DecodedProduct(HYMEC, ProductMetadata(), (analysis,)),
        RV.key: DecodedProduct(RV, ProductMetadata(), (rv,)),
    }, {}, RUN)
    assert state.precipitation_type == expected
    if expected == "unclassified":
        assert state.precipitation_active is True
        assert state.intensity_now == pytest.approx(amount * 12)
        assert state.precipitation_outlook == "active"


def test_wrong_raster_type_and_numeric_marker():
    original = gzip.decompress((FIXTURES / "rw.h5.gz").read_bytes())
    for defect, error in (("dataset", "dataset"), ("marker", "numeric")):
        output = BytesIO(original)
        with h5py.File(output, "r+") as file:
            if defect == "dataset":
                del file["dataset1/data1/data"]
                file.create_group("dataset1/data1/data")
            else:
                file["dataset1/data1/what"].attrs["undetect"] = "unknown"
        with pytest.raises(ValueError, match=error):
            Decoder(MagicMock()).decode(FetchResult(RW, True, None, data=output.getvalue()), (0, 0))


def test_archived_download_matches_requested_timestamp():
    raw = gzip.decompress((FIXTURES / "rw.h5.gz").read_bytes())
    with pytest.raises(ValueError, match="requested timestamp"):
        Decoder(MagicMock()).decode(FetchResult(RW, True, RUN, data=raw), (0, 0))


@pytest.mark.parametrize("mixed", [False, True])
def test_archive_rejects_duplicate_intervals_and_mixed_runs(mixed):
    import tarfile

    original = gzip.decompress((FIXTURES / "rv.tar.gz").read_bytes())
    output = BytesIO()
    with tarfile.open(fileobj=BytesIO(original)) as source, tarfile.open(fileobj=output, mode="w") as target:
        first, second = source.getmembers()[:2]
        target.addfile(first, source.extractfile(first))
        data = BytesIO(source.extractfile(second if mixed else first).read())
        if mixed:
            with h5py.File(data, "r+") as file:
                file["what"].attrs["time"] = np.bytes_("230000")
        member = tarfile.TarInfo("other-frame")
        member.size = len(data.getvalue())
        data.seek(0)
        target.addfile(member, data)
    with pytest.raises(ValueError, match="mixed runs or duplicate intervals"):
        Decoder(MagicMock()).decode(FetchResult(RV, True, None, data=output.getvalue()), (0, 0))


def test_cached_interval_matches_filename_to_the_minute():
    raw = gzip.decompress((FIXTURES / "rw.h5.gz").read_bytes())
    end = RUN.replace(minute=30)
    start = end - timedelta(hours=1)
    decoder = Decoder(MagicMock())
    for begin, finish in ((start + timedelta(hours=1), end), (start, end + timedelta(minutes=1))):
        with pytest.raises(ValueError, match="archive filename"):
            decoder.decode(FetchResult(RW, False, None, begin, finish, raw), (0, 0))
    assert decoder.decode(FetchResult(RW, False, None, start, end, raw), (0, 0)).values[0].valid_until == end


def test_duplicate_tar_member_name_is_rejected():
    import tarfile

    original = gzip.decompress((FIXTURES / "rv.tar.gz").read_bytes())
    output = BytesIO()
    with tarfile.open(fileobj=BytesIO(original)) as source, tarfile.open(fileobj=output, mode="w") as target:
        first, second = source.getmembers()[:2]
        target.addfile(first, source.extractfile(first))
        data = source.extractfile(second).read()
        second.name = first.name
        target.addfile(second, BytesIO(data))
    with pytest.raises(ValueError, match="Duplicate DWD archive member"):
        Decoder(MagicMock()).decode(FetchResult(RV, True, None, data=output.getvalue()), (0, 0))


@pytest.mark.parametrize(("key", "value"), [
    ("lon_0", "20"), ("lat_ts", "nan"), ("a", "invalid"), ("units", "km"), ("b", None), ("lon_0", "20 +lon_0=10"),
])
def test_changed_projection_in_original_file(key, value):
    data = BytesIO(gzip.decompress((FIXTURES / "rw.h5.gz").read_bytes()))
    with h5py.File(data, "r+") as f:
        where = f["where"].attrs
        definition = where["projdef"]
        if isinstance(definition, bytes):
            definition = definition.decode()
        parts = [part for part in definition.split() if not part.startswith(f"+{key}=")]
        if value is not None:
            parts.append(f"+{key}={value}")
        where["projdef"] = np.bytes_(" ".join(parts))
    with pytest.raises(ValueError, match="grid"):
        Decoder(MagicMock()).decode(FetchResult(RW, True, None, data=data.getvalue()), (0, 0))


def test_clock_tolerance_applies_to_analysis_and_freshness(freezer):
    raw = gzip.decompress((FIXTURES / "rv.tar.gz").read_bytes())
    decoder = Decoder(MagicMock())
    freezer.move_to(RUN - timedelta(minutes=2))
    forecast = decoder.decode(FetchResult(RV, True, None, data=raw), (0, 0))
    state = State({RV.key: forecast}, {}, datetime.now(UTC))
    assert state.is_product_fresh(RV)
    assert forecast.values[-1].valid_until == RUN + timedelta(hours=2)
    freezer.move_to(RUN - timedelta(minutes=2, seconds=1))
    assert not state.with_reference_time(datetime.now(UTC)).is_product_fresh(RV)
    with pytest.raises(ValueError, match="future"):
        decoder.decode(FetchResult(RV, False, None, data=raw), (0, 0))
