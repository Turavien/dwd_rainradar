"""Extract radar frames from DWD TAR archives."""

from collections.abc import Iterator
import tarfile

from .limits import (
    MAX_HDF5_BYTES,
    MAX_TAR_BYTES,
    MAX_TAR_EXPANDED_BYTES,
    MAX_TAR_MEMBERS,
)


class Extractor:
    """Read one radar frame at a time from an in-memory DWD product."""

    def iter_frames(self, data: bytes) -> Iterator[bytes]:
        """Validate the entire TAR structure before yielding regular members."""
        if len(data) > MAX_TAR_BYTES:
            raise ValueError("DWD TAR archive exceeds size limit.")

        names: set[str] = set()
        frames: list[tuple[int, int]] = []
        total_size = 0
        offset = 0
        count = 0
        block = tarfile.BLOCKSIZE
        zero_block = bytes(block)

        while offset + block <= len(data):
            header = data[offset:offset + block]
            if header == zero_block:
                break

            try:
                member = tarfile.TarInfo.frombuf(header, "utf-8", "surrogateescape")
            except tarfile.HeaderError as err:
                raise ValueError("Invalid DWD TAR header.") from err

            if member.type not in (
                tarfile.REGTYPE,
                tarfile.AREGTYPE,
                tarfile.DIRTYPE,
            ):
                raise ValueError("Unsupported DWD TAR member type.")

            if not 0 <= member.size <= MAX_HDF5_BYTES:
                raise ValueError(
                    "DWD TAR member exceeds size limit or has invalid size."
                )

            if member.isdir() and member.size != 0:
                raise ValueError("DWD TAR directory contains data.")

            count += 1
            if count > MAX_TAR_MEMBERS:
                raise ValueError("DWD TAR archive contains too many members.")

            start = offset + block
            end = start + member.size
            if end > len(data):
                raise ValueError("Incomplete DWD TAR member.")

            offset = start + ((member.size + block - 1) // block) * block

            if member.isdir():
                continue

            if member.name in names:
                raise ValueError(f"Duplicate DWD archive member: {member.name}")
            names.add(member.name)

            total_size += member.size
            if total_size > MAX_TAR_EXPANDED_BYTES:
                raise ValueError("DWD TAR member contents exceed total size limit.")

            frames.append((start, end))

        if (
            len(data) % block
            or len(data) - offset < 2 * block
            or data.count(0, offset) != len(data) - offset
        ):
            raise ValueError("Invalid DWD TAR end marker or padding.")

        for start, end in frames:
            yield data[start:end]
