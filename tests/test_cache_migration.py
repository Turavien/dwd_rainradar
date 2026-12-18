"""Exercise the on-disk cache migration with real files and directories."""

import errno
import os
import subprocess
import sys
from textwrap import dedent
from pathlib import Path
from unittest.mock import patch

import pytest

from custom_components.dwd_rainradar import cache_migration as migration


class TestArchiveMigration:
    @pytest.fixture(autouse=True)
    def setup_archive(self, tmp_path: Path) -> None:
        self.config = tmp_path
        self.source = self.config / "dwd_rainradar"
        self.target = self.config / ".cache" / "dwd_rainradar"

    def migrate(self):
        migration.migrate_archive(self.config)

    def copy_across_devices(self, source: Path, target: Path):
        fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            directory = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                migration._copy_across_devices(fd, directory, target.name)
            finally:
                os.close(directory)
        finally:
            os.close(fd)

    def test_fresh_install(self):
        self.migrate()
        assert not self.source.exists()
        assert migration.cache_directory(self.config) == self.target

    def test_entire_tree_moves_once(self):
        (self.source / "unknown" / "empty").mkdir(parents=True)
        data = self.source / ".hidden"
        data.write_bytes(b"content")
        inode = data.stat().st_ino
        brands = self.target.parent / "brands"
        brands.mkdir(parents=True)
        self.migrate()
        self.migrate()
        assert not self.source.exists()
        assert (self.target / ".hidden").stat().st_ino == inode
        assert (self.target / "unknown" / "empty").is_dir()
        assert brands.is_dir()

    def test_merge_with_duplicates(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        for directory in (self.source, self.target):
            (directory / "metadata.json").write_bytes(b"{}")
        (self.source / "old").write_bytes(b"1")
        (self.target / "new").write_bytes(b"2")
        self.migrate()
        assert not self.source.exists()
        assert {f.name: f.read_bytes() for f in self.target.iterdir()} == {
            "metadata.json": b"{}",
            "old": b"1",
            "new": b"2",
        }

    def test_conflict_preserves_both_trees(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        (self.source / "other").touch()
        (self.source / "metadata.json").write_bytes(b"aaa")
        (self.target / "metadata.json").write_bytes(b"bbb")
        with pytest.raises(OSError, match=r"metadata\.json"):
            self.migrate()
        assert (self.source / "other").exists()
        assert (self.source / "metadata.json").read_bytes() == b"aaa"
        assert (self.target / "metadata.json").read_bytes() == b"bbb"

    @pytest.mark.parametrize("phase", ["preflight", "merge"])
    def test_nested_metadata_conflict_path(self, phase):
        relative = "rw/history/metadata.json"
        old = self.source / relative
        new = self.target / relative
        for path in (old, new):
            path.parent.mkdir(parents=True)
            path.write_bytes(b"old")
        merge = migration._merge

        def change_after_check(source, target):
            new.write_bytes(b"new")
            with patch.object(migration, "_merge", new=merge):
                merge(source, target)

        if phase == "preflight":
            new.write_bytes(b"new")
        with (
            patch.object(migration, "_merge", new=change_after_check if phase == "merge" else merge),
            pytest.raises(migration.ArchiveConflictError) as raised,
        ):
            self.migrate()
        assert old.read_bytes() == b"old"
        assert new.read_bytes() == b"new"
        assert str(raised.value) == f"Archive files differ: {relative}", "missing nested conflict path"

    def test_nested_type_conflict_path(self):
        relative = "rs/metadata.json"
        old, new = self.source / relative, self.target / relative
        old.parent.mkdir(parents=True)
        old.write_bytes(b"source")
        new.mkdir(parents=True)
        with pytest.raises(migration.ArchiveConflictError) as raised:
            self.migrate()
        assert old.read_bytes() == b"source"
        assert new.is_dir()
        assert str(raised.value) == f"Archive entry type conflict: {relative}", "missing nested conflict path"

    def test_type_conflict(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        (self.source / "rw").mkdir()
        (self.target / "rw").touch()
        with pytest.raises(OSError, match="rw"):
            self.migrate()
        assert (self.source / "rw").is_dir()

    def test_symlink_parent(self):
        self.source.mkdir()
        outside = self.config / "elsewhere"
        outside.mkdir()
        self.target.parent.symlink_to(outside)
        with pytest.raises(OSError):
            self.migrate()
        assert self.source.exists()
        assert list(outside.iterdir()) == []

    @pytest.mark.parametrize("relative", [".cache", "dwd_rainradar", ".cache/dwd_rainradar"])
    def test_directory_conflict_reports_full_path(self, relative):
        conflict = self.config / relative
        conflict.parent.mkdir(parents=True, exist_ok=True)
        conflict.write_bytes(b"conflict")
        if conflict != self.source:
            self.source.mkdir()
            (self.source / "radar").write_bytes(b"original")
        with pytest.raises(migration.ArchiveConflictError) as raised:
            self.migrate()
        assert str(raised.value) == f"Expected an archive directory: {conflict}"
        assert conflict.read_bytes() == b"conflict"
        if conflict != self.source:
            assert (self.source / "radar").read_bytes() == b"original"

    def test_permission_failure_keeps_source(self):
        self.source.mkdir()
        with (
            patch.object(migration.os, "rename", side_effect=PermissionError),
            pytest.raises(PermissionError),
        ):
            self.migrate()
        assert self.source.exists()
        assert not self.target.exists()

    def test_copy_failure_and_retry(self):
        self.source.mkdir()
        data = b"original radar"
        (self.source / "radar").write_bytes(data)
        exdev = OSError(errno.EXDEV, "cross-device")
        link = os.link

        def cross_device_link(src, dst, **kwargs):
            if os.path.samestat(Path(src).stat(), (self.source / "radar").stat()):
                raise exdev
            return link(src, dst, **kwargs)

        with (
            patch.object(migration.os, "rename", side_effect=exdev),
            patch.object(migration.os, "link", side_effect=cross_device_link),
        ):
            with (
                patch.object(
                    migration.shutil,
                    "copy2",
                    side_effect=OSError(errno.ENOSPC, "disk full"),
                ),
                pytest.raises(OSError),
            ):
                self.migrate()
            assert (self.source / "radar").read_bytes() == data
            assert list(self.target.iterdir()) == []
            self.migrate()
        assert (self.target / "radar").read_bytes() == data
        assert not self.source.exists()

    def test_retry_after_publication_before_unlink(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        (self.source / "radar").write_bytes(b"original")
        with (
            patch.object(migration.os, "unlink", side_effect=OSError("interrupted")),
            pytest.raises(OSError),
        ):
            self.migrate()
        assert (self.target / "radar").read_bytes() == b"original"
        assert (self.source / "radar").exists()
        self.migrate()
        assert not self.source.exists()

    def test_nested_symbolic_link_is_preserved_on_failure(self):
        self.source.mkdir()
        link = self.source / "unknown"
        link.symlink_to(self.config / "absent")
        with pytest.raises(OSError, match="Unsupported archive entry"):
            self.migrate()
        assert link.is_symlink()
        assert not self.target.exists()

    def test_directory_alias_is_rejected(self):
        self.source.mkdir()
        fd = os.open(self.source, os.O_RDONLY | os.O_DIRECTORY)
        try:
            with pytest.raises(OSError, match="directories coincide"):
                migration._check(fd, fd)
        finally:
            os.close(fd)
        assert self.source.is_dir()

    def test_merge_detects_late_conflict(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        old = self.source / "radar"
        new = self.target / "radar"
        old.write_bytes(b"original")
        new.write_bytes(b"original")
        check = migration._check

        def late_conflict(source, target):
            check(source, target)
            new.write_bytes(b"another value")

        with patch.object(migration, "_check", side_effect=late_conflict):
            with pytest.raises(OSError, match="files differ"):
                self.migrate()
        assert old.read_bytes() == b"original"
        assert new.read_bytes() == b"another value"

    def test_link_io_failure_keeps_original(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        old = self.source / "radar"
        old.write_bytes(b"original")
        with (
            patch.object(migration.os, "link", side_effect=OSError(errno.EIO, "I/O")),
            pytest.raises(OSError),
        ):
            self.migrate()
        assert old.read_bytes() == b"original"
        assert not (self.target / "radar").exists()

    def test_corrupt_cross_device_copy_is_not_published(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        old = self.source / "radar"
        old.write_bytes(b"original")
        with patch.object(
            migration.shutil,
            "copy2",
            side_effect=lambda src, dst: dst.write_bytes(b"truncated"),
        ):
            with pytest.raises(OSError, match="verification failed"):
                self.copy_across_devices(old, self.target / "radar")
        assert old.read_bytes() == b"original"
        assert list(self.target.iterdir()) == []

    def test_copy_process_exit_and_retry(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        source = self.source / "radar"
        target = self.target / "radar"
        source.write_bytes(b"original")
        child = dedent("""
            import os
            import sys
            from pathlib import Path
            sys.path.insert(0, sys.argv[1])
            import cache_migration

            def interrupt_copy(source, temporary):
                temporary.write_bytes(b"partial")
                os._exit(42)

            cache_migration.shutil.copy2 = interrupt_copy
            source, target = Path(sys.argv[2]), Path(sys.argv[3])
            fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
            directory = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
            cache_migration._copy_across_devices(fd, directory, target.name)
        """)
        result = subprocess.run(  # noqa: S603 - Fixed test program with separate path arguments.
            [
                sys.executable,
                "-B",
                "-c",
                child,
                Path(migration.__file__).parent,
                source,
                target,
            ],
            check=False,
            timeout=30,
        )
        assert result.returncode == 42
        assert source.read_bytes() == b"original"
        assert list(self.target.iterdir()) == []
        self.migrate()
        assert target.read_bytes() == b"original"
        assert not self.source.exists()

    def test_destination_created_while_copying(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        source = self.source / "radar"
        target = self.target / "radar"
        source.write_bytes(b"original")
        copy = migration.shutil.copy2

        def competing_write(src, temporary):
            copy(src, temporary)
            target.write_bytes(b"independent content")

        with patch.object(migration.shutil, "copy2", side_effect=competing_write):
            with pytest.raises(OSError, match="radar") as raised:
                self.copy_across_devices(source, target)
        assert isinstance(raised.value.__cause__, FileExistsError)
        assert source.read_bytes() == b"original"
        assert target.read_bytes() == b"independent content"
        assert list(self.target.iterdir()) == [target]

    def test_unsupported_copy_target_preserves_source(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        source = self.source / "radar"
        target = self.target / "radar"
        source.write_bytes(b"original")
        real_open = os.open

        def open_without_tmpfile(path, flags, *args, **kwargs):
            if flags & os.O_TMPFILE == os.O_TMPFILE:
                raise OSError(errno.EOPNOTSUPP, "unnamed files unsupported")
            return real_open(path, flags, *args, **kwargs)

        with patch.object(os, "open", side_effect=open_without_tmpfile):
            with pytest.raises(OSError, match="unnamed files unsupported") as raised:
                self.copy_across_devices(source, target)
        assert target.name in str(raised.value)
        assert source.read_bytes() == b"original"
        assert list(self.target.iterdir()) == []


    @pytest.mark.parametrize("side", ["source", "target"])
    @pytest.mark.parametrize("kind", ["file", "directory", "fifo"])
    @pytest.mark.parametrize("reverse", [False, True])
    def test_rejects_late_unsafe_entry(self, side, kind, reverse):
        """Never follow a substituted entry after the initial conflict scan."""
        self.source.mkdir()
        self.target.mkdir(parents=True)
        outside = self.config / "outside"
        outside.mkdir()
        (outside / "protected").write_bytes(b"untouched")
        old = self.source / "radar"
        new = self.target / "radar"
        if kind == "directory":
            old.mkdir()
            (old / "protected").write_bytes(b"original")
            new.mkdir()
        else:
            old.write_bytes(b"original")
            new.write_bytes(b"original")
        changed = old if side == "source" else new
        preserved = changed.with_name("preserved")
        merge = migration._merge

        def substitute(source, target):
            changed.rename(preserved)
            if kind == "fifo":
                os.mkfifo(changed)
            else:
                changed.symlink_to(outside if kind == "directory" else outside / "protected")
            listdir = os.listdir
            with (
                patch.object(migration, "_merge", new=merge),
                patch.object(migration.os, "listdir", side_effect=lambda fd: sorted(listdir(fd), reverse=reverse)),
            ):
                merge(source, target)

        with patch.object(migration, "_merge", side_effect=substitute):
            with pytest.raises(OSError):
                self.migrate()
        assert (outside / "protected").read_bytes() == b"untouched"
        assert changed.is_fifo() if kind == "fifo" else changed.is_symlink()
        if side == "target":
            assert preserved.exists()
            if kind == "directory":
                assert preserved.is_dir()
                assert (old / "protected").read_bytes() == b"original"
            else:
                assert preserved.read_bytes() == old.read_bytes() == b"original"
        else:
            # Migration is retryable, not transactional. A safe entry may
            # have moved before the later unsafe entry caused the abort.
            saved = [path for path in (preserved, self.target / preserved.name) if path.exists()]
            assert len(saved) == 1
            if kind == "directory":
                assert (saved[0] / "protected").read_bytes() == b"original"
            else:
                assert saved[0].read_bytes() == b"original"

    def test_changed_source_name_is_not_removed(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        old = self.source / "radar"
        old.write_bytes(b"original")
        link = migration._link_file

        def replace_source(fd, directory, name):
            old.rename(self.source / "preserved")
            old.write_bytes(b"replacement")
            link(fd, directory, name)

        with patch.object(migration, "_link_file", side_effect=replace_source):
            with pytest.raises(OSError, match="changed during migration"):
                self.migrate()
        assert old.read_bytes() == b"replacement"
        assert (self.source / "preserved").read_bytes() == b"original"
        assert (self.target / "radar").read_bytes() == b"original"

    def test_changed_target_name_preserves_original(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        old = self.source / "radar"
        old.write_bytes(b"original")
        new = self.target / "radar"
        fsync = os.fsync

        def replace_target(fd):
            fsync(fd)
            if new.exists() and os.path.samestat(os.fstat(fd), new.stat()):
                new.rename(self.target / "preserved")
                new.write_bytes(b"replacement")

        with patch.object(migration.os, "fsync", side_effect=replace_target):
            with pytest.raises(OSError, match="changed during migration"):
                self.migrate()
        assert old.read_bytes() == b"original"
        assert new.read_bytes() == b"replacement"
        assert (self.target / "preserved").read_bytes() == b"original"

    def test_nested_merge_preserves_inode(self):
        old = self.source / "rw" / "nested" / "radar"
        old.parent.mkdir(parents=True)
        old.write_bytes(b"original")
        inode = old.stat().st_ino
        self.target.mkdir(parents=True)
        self.migrate()
        assert not self.source.exists()
        assert (self.target / "rw" / "nested" / "radar").stat().st_ino == inode

    def test_merge_identical_files_different_inodes(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        payload = b"x" * (migration._COPY_CHUNK_BYTES + 1)
        (self.source / "radar").write_bytes(payload)
        (self.target / "radar").write_bytes(payload)
        self.migrate()
        assert not self.source.exists()
        assert (self.target / "radar").read_bytes() == payload

    def test_equal_length_conflict_preserves_both_files(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        (self.source / "radar").write_bytes(b"abc")
        (self.target / "radar").write_bytes(b"xyz")
        with pytest.raises(OSError, match="files differ"):
            self.migrate()
        assert (self.source / "radar").read_bytes() == b"abc"
        assert (self.target / "radar").read_bytes() == b"xyz"

    def test_merge_directory_alias_is_rejected(self):
        self.source.mkdir()
        fd = os.open(self.source, os.O_RDONLY | os.O_DIRECTORY)
        try:
            with pytest.raises(OSError, match="directories coincide"):
                migration._merge(fd, fd)
        finally:
            os.close(fd)

    def test_entry_disappears_during_merge(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        old = self.source / "radar"
        old.write_bytes(b"original")
        listdir = os.listdir
        merge = migration._merge

        def vanish(directory):
            names = listdir(directory)
            old.rename(self.source / "preserved")
            return names

        def merge_after_scan(source, target):
            with patch.object(migration.os, "listdir", side_effect=vanish):
                merge(source, target)

        with patch.object(migration, "_merge", side_effect=merge_after_scan):
            with pytest.raises(OSError, match="disappeared"):
                self.migrate()
        assert (self.source / "preserved").read_bytes() == b"original"
        assert list(self.target.iterdir()) == []

    def test_cache_directory_replaced_after_preflight(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        (self.source / "radar").write_bytes(b"original")
        outside = self.config / "outside"
        outside.mkdir()
        check = migration._check

        def replace_cache(source, target):
            check(source, target)
            self.target.parent.rename(self.config / "preserved")
            self.target.parent.symlink_to(outside)

        with patch.object(migration, "_check", side_effect=replace_cache):
            with pytest.raises(OSError, match="changed during migration"):
                self.migrate()
        assert (self.source / "radar").read_bytes() == b"original"
        assert list(outside.iterdir()) == []

    def test_target_directory_replaced_after_preflight(self):
        self.source.mkdir()
        self.target.mkdir(parents=True)
        (self.source / "radar").write_bytes(b"original")
        outside = self.config / "outside"
        outside.mkdir()
        check = migration._check

        def replace_target(source, target):
            check(source, target)
            self.target.rename(self.config / "preserved")
            self.target.symlink_to(outside)

        with patch.object(migration, "_check", side_effect=replace_target):
            with pytest.raises(OSError, match="changed during migration"):
                self.migrate()
        assert (self.source / "radar").read_bytes() == b"original"
        assert list(outside.iterdir()) == []
        assert list((self.config / "preserved").iterdir()) == []
