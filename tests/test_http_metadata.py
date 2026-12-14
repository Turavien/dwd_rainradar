"""Test the HTTP cache validator allowlist and local metadata boundary."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from types import SimpleNamespace

import pytest

from custom_components.dwd_rainradar.http_metadata import validated_metadata
from custom_components.dwd_rainradar.models import FetchResult, ProductMetadata
from custom_components.dwd_rainradar.products import RW
from custom_components.dwd_rainradar.storage import Storage

DATE = "Sun, 13 Dec 2026 21:55:38 GMT"


@pytest.mark.parametrize("value", ['""', '"6b1f145a-1888c"', 'W/"weak"', '"' + 'x' * 1022 + '"'])
def test_valid_etag(value):
    assert validated_metadata(value, DATE) == ProductMetadata(value, DATE)


@pytest.mark.parametrize("value", [None, 42, "", "unquoted", "*", '"a", "b"', '"a b"', '"a\r\nb"', '"ä"', '"' + 'x' * 1023 + '"'])
def test_invalid_etag(value):
    assert validated_metadata(value, DATE) == ProductMetadata(last_modified=DATE)


@pytest.mark.parametrize("value", [None, 42, "", DATE + " ", "Sun, 13 Dec 2026 21:55:38 UTC", "Sun, 31 Feb 2026 21:55:38 GMT", "Sun, 13 Dec 2026 25:55:38 GMT", "Mon, 13 Dec 2026 21:55:38 GMT", "Sun, 13 Dec 0000 21:55:38 GMT"])
def test_invalid_last_modified(value):
    assert validated_metadata('"tag"', value) == ProductMetadata(etag='"tag"')


def test_disk_metadata_validation(tmp_path):
    storage = Storage(SimpleNamespace(config=SimpleNamespace(config_dir=str(tmp_path))))
    end = datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(minutes=5)
    payload = b"test-data"
    product_path = storage._store_file(FetchResult(RW, True, end, end - RW.interval, end, payload))
    path = product_path.parent / "metadata.json"
    record = {"filename": product_path.name, "sha256": sha256(payload).hexdigest()}
    path.write_text(json.dumps({**record, "etag": 'W/"tag"', "last_modified": DATE}), encoding="utf-8")
    assert storage._read_metadata("rw") == ProductMetadata('W/"tag"', DATE)
    path.write_text(json.dumps({**record, "etag": '"tag"', "last_modified": "invalid"}), encoding="utf-8")
    assert storage._read_metadata("rw") == ProductMetadata()
    storage._write_metadata("rw", ProductMetadata("invalid", DATE), product_path, payload)
    assert json.loads(path.read_text(encoding="utf-8")) == {**record, "etag": None, "last_modified": DATE}
    assert storage._read_metadata("rw") == ProductMetadata(last_modified=DATE)
