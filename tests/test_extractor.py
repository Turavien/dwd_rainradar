"""Test DWD Rain Radar TAR extractor."""

import bz2
import gzip
from io import BytesIO
import lzma
import tarfile

import pytest

from custom_components.dwd_rainradar.extractor import Extractor


def _build_tar() -> bytes:
    """Build a TAR archive containing files and a directory."""

    buffer = BytesIO()

    with tarfile.open(
        fileobj=buffer,
        mode="w",
    ) as archive:

        directory = tarfile.TarInfo(
            "nested",
        )

        directory.type = tarfile.DIRTYPE

        archive.addfile(
            directory,
        )

        for filename, content in (
            (
                "first.h5",
                b"first",
            ),
            (
                "nested/second.h5",
                b"second",
            ),
        ):

            member = tarfile.TarInfo(
                filename,
            )

            member.size = len(
                content
            )

            archive.addfile(
                member,
                BytesIO(
                    content
                ),
            )

    return buffer.getvalue()


def test_extract_returns_only_regular_files() -> None:
    """Test regular TAR members are returned and directories ignored."""

    assert list(Extractor().iter_frames(_build_tar())) == [b"first", b"second"]


def test_extract_rejects_corrupted_first_header() -> None:
    """Reject an invalid first header before processing any data."""

    data = bytearray(_build_tar())
    data[0] ^= 1

    with pytest.raises(
        ValueError,
        match="Invalid DWD TAR header",
    ):
        list(Extractor().iter_frames(bytes(data)))


def test_extract_rejects_short_member_read():
    """Reject an actually truncated member rather than partial data."""

    # Directory header, file header and only three of five data bytes.
    data = _build_tar()[:1027]

    with pytest.raises(
        ValueError,
        match="Incomplete DWD TAR member",
    ):
        list(Extractor().iter_frames(data))


@pytest.mark.parametrize(
    "compression",
    [gzip.compress, bz2.compress, lzma.compress],
)
def test_extract_rejects_compressed_archives(compression):
    """Never decompress an outer TAR container automatically."""

    with pytest.raises((ValueError, tarfile.TarError)):
        list(Extractor().iter_frames(compression(_build_tar())))


@pytest.mark.parametrize(
    "kind",
    [
        tarfile.SYMTYPE,
        tarfile.LNKTYPE,
        tarfile.FIFOTYPE,
        tarfile.CHRTYPE,
        tarfile.BLKTYPE,
        tarfile.GNUTYPE_SPARSE,
        tarfile.XHDTYPE,
        tarfile.XGLTYPE,
        tarfile.GNUTYPE_LONGNAME,
        tarfile.GNUTYPE_LONGLINK,
    ],
)
def test_extract_rejects_unsupported_headers(kind):
    """Reject unsupported member types before processing their contents."""

    member = tarfile.TarInfo("unsupported")
    member.type = kind

    data = (
        member.tobuf(format=tarfile.USTAR_FORMAT)
        + bytes(1024)
    )

    with pytest.raises(
        ValueError,
        match="Unsupported DWD TAR member type",
    ):
        list(Extractor().iter_frames(data))


def test_extract_rejects_negative_member_size():
    """Reject invalid size fields in GNU-format headers."""

    member = tarfile.TarInfo("negative.h5")
    member.size = -1

    data = (
        member.tobuf(format=tarfile.GNU_FORMAT)
        + bytes(1024)
    )

    with pytest.raises(ValueError, match="invalid size"):
        list(Extractor().iter_frames(data))


def test_extract_rejects_nonempty_directory():
    """Directory entries must not contain data."""

    member = tarfile.TarInfo("directory")
    member.type = tarfile.DIRTYPE
    member.size = 1

    data = (
        member.tobuf(format=tarfile.USTAR_FORMAT)
        + bytes(1536)
    )

    with pytest.raises(
        ValueError,
        match="directory contains data",
    ):
        list(Extractor().iter_frames(data))


def test_extract_rejects_corrupted_later_header():
    """Reject a damaged archive before yielding even its first frame."""

    data = bytearray(_build_tar())

    # Damage the checksum of the second regular member's header.
    data[1536] ^= 1

    with pytest.raises(
        ValueError,
        match="Invalid DWD TAR header",
    ):
        next(Extractor().iter_frames(bytes(data)))


@pytest.mark.parametrize(
    "data",
    [
        _build_tar()[:2560],
        _build_tar()[:3072],
        _build_tar() + b"x",
        _build_tar()[:-1] + b"x",
    ],
    ids=[
        "no-end-blocks",
        "one-end-block",
        "unaligned",
        "nonzero-padding",
    ],
)
def test_extract_rejects_invalid_archive_end(data):
    """Reject missing end blocks and unexpected trailing content."""

    with pytest.raises(
        ValueError,
        match="Invalid DWD TAR end marker or padding",
    ):
        list(Extractor().iter_frames(data))


def test_extract_accepts_exact_resource_limits(monkeypatch):
    """Accept an archive exactly at every resource limit."""

    data = _build_tar()

    monkeypatch.setattr(
        "custom_components.dwd_rainradar.extractor.MAX_TAR_BYTES",
        len(data),
    )
    monkeypatch.setattr(
        "custom_components.dwd_rainradar.extractor.MAX_HDF5_BYTES",
        6,
    )
    monkeypatch.setattr(
        "custom_components.dwd_rainradar.extractor.MAX_TAR_EXPANDED_BYTES",
        11,
    )
    monkeypatch.setattr(
        "custom_components.dwd_rainradar.extractor.MAX_TAR_MEMBERS",
        3,
    )

    assert list(Extractor().iter_frames(data)) == [
        b"first",
        b"second",
    ]


@pytest.mark.parametrize(
    ("limit", "value", "message"),
    [
        (
            "MAX_TAR_BYTES",
            10239,
            "archive exceeds size limit",
        ),
        (
            "MAX_HDF5_BYTES",
            5,
            "member exceeds size limit",
        ),
        (
            "MAX_TAR_EXPANDED_BYTES",
            10,
            "contents exceed total size limit",
        ),
        (
            "MAX_TAR_MEMBERS",
            2,
            "too many members",
        ),
    ],
)
def test_extract_rejects_resource_limit_overflow(
    monkeypatch,
    limit,
    value,
    message,
):
    """Enforce each independent archive resource limit."""

    monkeypatch.setattr(
        f"custom_components.dwd_rainradar.extractor.{limit}",
        value,
    )

    with pytest.raises(ValueError, match=message):
        list(Extractor().iter_frames(_build_tar()))


def test_extract_rejects_duplicate_member_names():
    """Never accept repeated regular member names."""

    buffer = BytesIO()

    with tarfile.open(
        fileobj=buffer,
        mode="w",
    ) as archive:
        for _ in range(2):
            member = tarfile.TarInfo("same.h5")
            member.size = 1
            archive.addfile(member, BytesIO(b"x"))

    with pytest.raises(
        ValueError,
        match="Duplicate DWD archive member",
    ):
        list(Extractor().iter_frames(buffer.getvalue()))
