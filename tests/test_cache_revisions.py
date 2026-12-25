"""Verify HTTP validators cannot survive a mismatched archive revision."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.dwd_rainradar.models import FetchResult, ProductMetadata
from custom_components.dwd_rainradar.products import HYMEC, RS, RV, RW
from custom_components.dwd_rainradar.storage import Storage


@pytest.fixture
def storage(tmp_path):
    return Storage(SimpleNamespace(config=SimpleNamespace(config_dir=str(tmp_path))))


def result(product=RW, age=0, payload=b"original", tag='"old"'):
    end = datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(minutes=5, hours=age)
    return FetchResult(product, True, end, end - product.interval, end, payload, ProductMetadata(etag=tag))


@pytest.mark.parametrize("product", [RW, RS, RV, HYMEC], ids=lambda product: product.key)
def test_revision_roundtrip(storage, product):
    accepted = result(product)
    storage._store_product(accepted, True)
    record = json.loads(storage._get_metadata_path(product.key).read_text())
    assert record == {
        "filename": storage._build_filename(product, accepted.valid_from, accepted.valid_until),
        "sha256": sha256(accepted.data).hexdigest(), "etag": accepted.metadata.etag, "last_modified": None,
    }
    assert storage._read_metadata(product.key) == accepted.metadata
    assert storage._read_latest_product(product).metadata == accepted.metadata
    assert storage._read_product(product, accepted.valid_from).metadata == accepted.metadata


@pytest.mark.parametrize("defect", ["legacy", "missing-digest", "invalid-digest", "wrong-digest", "other-name", "traversal"])
def test_unbound_or_invalid_record_is_ignored(storage, defect):
    accepted = result()
    storage._store_product(accepted, True)
    path = storage._get_metadata_path(RW.key)
    record = json.loads(path.read_text())
    if defect == "legacy":
        record = {"etag": record["etag"], "last_modified": None}
    elif defect == "missing-digest":
        record.pop("sha256")
    elif defect == "invalid-digest":
        record["sha256"] = "g" * 64
    elif defect == "wrong-digest":
        record["sha256"] = "0" * 64
    elif defect == "other-name":
        record["filename"] = "other.hdf5"
    else:
        record["filename"] = "../" + record["filename"]
    path.write_text(json.dumps(record))
    assert storage._read_metadata(RW.key) == ProductMetadata()
    cached = storage._read_latest_product(RW)
    assert cached.metadata == ProductMetadata()
    assert cached.data == accepted.data


def test_same_filename_same_size_replacement_drops_old_validators(storage):
    accepted = result(payload=b"original")
    storage._store_product(accepted, True)
    revised = result(payload=b"modified", tag='"new"')
    # Use the exact same interval, even if the clock advanced a minute.
    revised.valid_from, revised.valid_until = accepted.valid_from, accepted.valid_until
    storage._store_file(revised)
    assert storage._read_metadata(RW.key) == ProductMetadata()
    assert storage._read_latest_product(RW).metadata == ProductMetadata()
    storage._store_product(revised, True)
    assert storage._read_metadata(RW.key) == revised.metadata


def test_metadata_write_failure_preserves_payload_without_old_validators(storage):
    accepted = result()
    storage._store_product(accepted, True)
    revised = result(payload=b"revised", tag='"new"')
    revised.valid_from, revised.valid_until = accepted.valid_from, accepted.valid_until
    with patch.object(storage, "_write_metadata", side_effect=OSError("metadata write failed")):
        with pytest.raises(OSError, match="metadata write failed"):
            storage._store_product(revised, True)
    restarted = Storage(SimpleNamespace(config=SimpleNamespace(config_dir=str(storage._base_directory.parent.parent))))
    assert restarted._read_metadata(RW.key) == ProductMetadata()
    cached = restarted._read_latest_product(RW)
    assert cached.data == revised.data and cached.metadata == ProductMetadata()


def test_older_file_never_inherits_latest_validators(storage):
    older = result(age=1)
    latest = result(tag='"latest"')
    storage._store_product(older, False)
    storage._store_product(latest, True)
    # Same bytes at different timestamps are not enough to share validators.
    assert storage._read_product(RW, older.valid_from).metadata == ProductMetadata()
    assert storage._read_latest_product(RW).metadata == latest.metadata
    storage._store_product(older, True)
    assert storage._read_metadata(RW.key) == ProductMetadata()
    assert storage._read_product(RW, older.valid_from).metadata == older.metadata
    assert storage._read_latest_product(RW).metadata == ProductMetadata()


def test_historical_read_skips_metadata_and_hash(storage):
    accepted = result()
    storage._store_product(accepted, True)
    with patch.object(storage, "_read_metadata", side_effect=AssertionError("unexpected metadata read")), patch(
        "custom_components.dwd_rainradar.storage.sha256", side_effect=AssertionError("unexpected hash"),
    ):
        cached = storage._read_product(RW, accepted.valid_from, include_metadata=False)
    assert cached.data == accepted.data and cached.metadata == ProductMetadata()


@pytest.mark.parametrize("defect", ["deleted", "oversized"])
def test_unreadable_latest_data_drops_validators(storage, defect, monkeypatch):
    accepted = result()
    storage._store_product(accepted, True)
    path = storage.get_product_directory(RW.key) / storage._build_filename(RW, accepted.valid_from, accepted.valid_until)
    if defect == "deleted":
        path.unlink()
    else:
        monkeypatch.setattr("custom_components.dwd_rainradar.storage.product_size_limit", lambda product: 1)
    assert storage._read_metadata(RW.key) == ProductMetadata()


def test_unknown_product_never_reuses_valid_metadata(storage):
    accepted = result()
    storage._store_product(accepted, True)
    record = storage._get_metadata_path(RW.key).read_bytes()
    unknown = "unknown"
    directory = storage._ensure_product_directory(unknown)
    metadata_path = storage._get_metadata_path(unknown)
    metadata_path.write_bytes(record)
    filename = json.loads(record)["filename"]
    (directory / filename).write_bytes(accepted.data)
    assert storage._read_metadata(unknown) == ProductMetadata()
    assert storage._read_metadata(RW.key) == accepted.metadata
    assert metadata_path.read_bytes() == record
    assert (directory / filename).read_bytes() == accepted.data
