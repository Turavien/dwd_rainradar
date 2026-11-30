"""Extract radar frames from DWD TAR archives."""

from collections.abc import Iterator
from io import BytesIO
import tarfile


class Extractor:
    """Read one radar frame at a time from an in-memory DWD product."""

    def iter_frames(self, data: bytes) -> Iterator[bytes]:
        """Yield each regular member once, retaining only its name."""
        names: set[str] = set()
        with tarfile.open(fileobj=BytesIO(data)) as archive:
            for member in archive:
                if not member.isfile():
                    continue
                if member.name in names:
                    raise ValueError(f"Duplicate DWD archive member: {member.name}")
                names.add(member.name)
                file = archive.extractfile(member)
                if file is not None:
                    with file:
                        yield file.read()
