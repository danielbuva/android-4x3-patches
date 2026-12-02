"""Publish a completed APK without exposing an intermediate output."""

from __future__ import annotations

import errno
import os
from pathlib import Path
import shutil
import sys
import tempfile

from .errors import PatchError


def output_path(source: Path, requested: Path, *, force: bool = False) -> Path:
    requested = requested.expanduser()
    # Resolve directories, but never follow the destination's last symlink.
    output = requested.parent.resolve() / requested.name
    if output.is_symlink():
        raise PatchError(f"choose a regular output path instead of a symbolic link: {output}")
    if output.exists():
        if source.samefile(output):
            raise PatchError("input and output APK paths must differ")
        if not force or not output.is_file():
            raise PatchError(f"output exists; choose a new file or use --force to replace a file: {output}")
    return output


def _publish_new(ready: Path, output: Path) -> None:
    if os.name == "nt":
        os.rename(ready, output)  # Windows fails if the destination exists.
        return
    try:
        os.link(ready, output)
        return
    except OSError as exc:
        if exc.errno not in {errno.EPERM, errno.ENOSYS, errno.EOPNOTSUPP}:
            raise

    # FAT/exFAT lack hard links. Request the OS's exclusive rename operation.
    import ctypes
    libc = ctypes.CDLL(None, use_errno=True)
    paths = (os.fsencode(ready), os.fsencode(output))
    if sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        status = libc.renamex_np(*paths, 4)  # RENAME_EXCL
    elif sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        status = libc.renameat2(-100, paths[0], -100, paths[1], 1)  # AT_FDCWD, RENAME_NOREPLACE
    else:
        raise PatchError("this filesystem cannot safely publish a new APK; choose a different output folder")
    if status:
        reason = ctypes.get_errno()
        raise OSError(reason, os.strerror(reason), str(output))


def publish_apk(verified: Path, output: Path, *, force: bool = False) -> None:
    """Publish on the destination filesystem. Preserve the verified work file."""
    with tempfile.TemporaryDirectory(prefix=".android4x3-", dir=output.parent) as directory:
        ready = Path(directory) / "verified.apk"
        try:
            os.link(verified, ready)
        except OSError:
            # Cross-volume output and filesystems without hard links require a copy.
            shutil.copyfile(verified, ready)
        try:
            if force:
                os.replace(ready, output)
            else:
                _publish_new(ready, output)
        except FileExistsError as exc:
            raise PatchError(f"output exists; choose a new output filename: {output}") from exc
