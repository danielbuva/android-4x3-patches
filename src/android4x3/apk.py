"""APK inspection, selective extraction, and structure-preserving repacking."""

from __future__ import annotations

import copy
import fnmatch
import hashlib
import importlib.util
import os
import shutil
import stat
import struct
import sys
import tempfile
import threading
import zipfile
import zlib
from contextlib import contextmanager
from pathlib import Path
from functools import lru_cache
from types import ModuleType
from typing import Iterator

from .errors import PatchError
from .manifest import ManifestInfo, parse_manifest
from .output import output_path


# APKs use classic ZIP offsets, but game assets can legitimately exceed 2 GiB.
# Bound work before zipfile allocates its central directory or inflates data.
MAX_ARCHIVE_BYTES = 0xFFFFFFFE
MAX_DIRECTORY_BYTES = 16 * 1024 * 1024
MAX_EXPANDED_BYTES = 8 * 1024**3
MAX_MANIFEST_BYTES = 4 * 1024**2
_ZIP_WRITE_LOCK = threading.RLock()


def _validate_name(name: str) -> None:
    parts = name.removesuffix("/").split("/")
    if (
        not name or any(part in {"", ".", ".."} for part in parts)
        or "\\" in name or ":" in name or any(ord(ch) < 32 or ord(ch) == 127 for ch in name)
    ):
        raise PatchError(f"unsafe APK entry path: {name!r}")


@contextmanager
def open_archive(path: Path) -> Iterator[zipfile.ZipFile]:
    """Open a bounded Android ZIP for reading through one file descriptor."""
    try:
        with path.open("rb") as file:
            if os.fstat(file.fileno()).st_size > MAX_ARCHIVE_BYTES:
                raise PatchError("APK exceeds the classic ZIP size limit (4 GiB)")
            # Use the same EOCD parser as ZipFile, including archive comments.
            # ZipFile itself allocates the entire declared directory on open.
            end = zipfile._EndRecData(file)
            if not end:
                raise PatchError("not a valid APK/ZIP archive: missing end record")
            if (end[zipfile._ECD_SIGNATURE] != zipfile.stringEndArchive
                    or end[zipfile._ECD_DISK_NUMBER] or end[zipfile._ECD_DISK_START]):
                raise PatchError("ZIP64 and multi-disk APKs are unsupported")
            if end[zipfile._ECD_SIZE] > MAX_DIRECTORY_BYTES:
                raise PatchError("APK directory exceeds the 16 MiB inspection limit")
            with zipfile.ZipFile(file) as archive:
                infos = archive.infolist()
                if len(infos) != end[zipfile._ECD_ENTRIES_TOTAL]:
                    raise PatchError("inconsistent APK directory entry count")
                if len(infos) != len(archive.NameToInfo):
                    raise PatchError("APK has duplicate entries")
                expanded = 0
                for info in infos:
                    _validate_name(info.orig_filename)
                    if info.filename != info.orig_filename:
                        _validate_name(info.filename)
                    if info.filename == "AndroidManifest.xml" and info.file_size > MAX_MANIFEST_BYTES:
                        raise PatchError("AndroidManifest.xml exceeds the 4 MiB inspection limit")
                    kind = stat.S_IFMT(info.external_attr >> 16)
                    if info.create_system == 3 and kind not in {0, stat.S_IFREG, stat.S_IFDIR}:
                        raise PatchError(f"special filesystem entry is unsupported: {info.filename!r}")
                    if info.flag_bits & 1:
                        raise PatchError("encrypted APK entries are unsupported")
                    if info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
                        raise PatchError(f"unsupported APK compression method for {info.filename!r}")
                    if info.compress_type == zipfile.ZIP_STORED and info.file_size != info.compress_size:
                        raise PatchError(f"inconsistent stored size for {info.filename!r}")
                    if info.file_size > MAX_ARCHIVE_BYTES or info.compress_size > MAX_ARCHIVE_BYTES:
                        raise PatchError(f"APK member exceeds the classic ZIP size limit: {info.filename!r}")
                    expanded += info.file_size
                if expanded > MAX_EXPANDED_BYTES:
                    raise PatchError("APK expanded data exceeds the 8 GiB processing limit")
                yield archive
    except (zipfile.BadZipFile, EOFError, UnicodeError, NotImplementedError, zlib.error, struct.error) as exc:
        raise PatchError(f"invalid APK/ZIP archive: {exc}") from exc


def inspect_apk(path: Path) -> ManifestInfo:
    with open_archive(path) as archive:
        try:
            entry = archive.getinfo("AndroidManifest.xml")
        except KeyError as exc:
            raise PatchError("APK is missing AndroidManifest.xml") from exc
        with archive.open(entry) as member:
            return parse_manifest(member.read(MAX_MANIFEST_BYTES))


def resolve_entries(apk: Path, required: tuple[str, ...], extra_globs: tuple[str, ...]) -> list[str]:
    with open_archive(apk) as archive:
        names = [info.filename for info in archive.infolist() if not info.is_dir()]
    selected: set[str] = set()
    missing: list[str] = []
    for pattern in (*required, *extra_globs):
        matches = [name for name in names if fnmatch.fnmatchcase(name, pattern)]
        if not matches and pattern in required:
            missing.append(pattern)
        selected.update(matches)
    if missing:
        raise PatchError("missing required APK entries: " + ", ".join(missing))
    return sorted(selected)


def _safe_destination(root: Path, entry: str) -> Path:
    _validate_name(entry)
    # Also reject Windows device names and trailing-space/dot aliases on Unix.
    for part in entry.split("/"):
        device = part.partition(".")[0].rstrip().upper()
        serial_device = len(device) == 4 and device[:3] in {"COM", "LPT"} and device[3] in "123456789¹²³"
        if (
            part.endswith((" ", ".")) or any(c in part for c in '<>"|?*')
            or device in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} or serial_device
        ):
            raise PatchError(f"unsafe APK entry path: {entry!r}")
    relative = Path(entry)
    destination = (root / relative).resolve()
    try:
        destination.relative_to(root.resolve())
    except ValueError as exc:
        raise PatchError(f"unsafe APK entry path: {entry}") from exc
    return destination


def extract_entries(apk: Path, entries: list[str], root: Path) -> dict[str, Path]:
    result: dict[str, Path] = {}
    with open_archive(apk) as archive:
        for entry in entries:
            destination = _safe_destination(root, entry)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry, "r") as source, destination.open("xb") as target:
                shutil.copyfileobj(source, target, length=1024 * 1024)
            result[entry] = destination
    return result


@lru_cache(maxsize=2)
def _branding_backend(repo_root: Path) -> ModuleType:
    path = repo_root / "tools" / "apkvision_neutralize.py"
    spec = importlib.util.spec_from_file_location("android4x3_optional_branding", path)
    if spec is None or spec.loader is None:
        raise PatchError("optional branding backend is unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _plain_plan(backend: ModuleType, input_apk: Path, output_apk: Path, replacements: dict[str, Path]):
    plan = backend.PatchPlan(input_path=input_apk.resolve(), output_path=output_apk.resolve())
    with open_archive(input_apk) as archive:
        infos = archive.infolist()
        names = {info.filename for info in infos}
        for entry, path in replacements.items():
            if entry not in names:
                raise PatchError(f"replacement target disappeared from APK: {entry}")
            plan.replacement_files[entry] = path.resolve()
        for info in infos:
            plan.alignments[info.filename] = backend._wanted_alignment(archive, info)
            if backend._is_signature_entry(info.filename):
                plan.removed_entries.add(info.filename)
                plan.signature_entries += 1
    return plan


def _strip_repack_extra_fields(extra: bytes) -> bytes:
    """Drop stale ZIP64/zipalign fields while retaining unknown metadata."""
    cursor = 0
    kept = bytearray()
    while cursor + 4 <= len(extra):
        field_id, size = struct.unpack_from("<HH", extra, cursor)
        end = cursor + 4 + size
        if end > len(extra):
            return extra
        if field_id not in {0x0001, 0xD935}:
            kept.extend(extra[cursor:end])
        cursor = end
    return bytes(kept) if cursor == len(extra) else extra


def _is_v1_signature(name: str) -> bool:
    upper = name.upper()
    if not upper.startswith("META-INF/"):
        return False
    leaf = upper[len("META-INF/") :]
    if "/" in leaf:
        return False
    return leaf == "MANIFEST.MF" or leaf.startswith("SIG-") or leaf.endswith(
        (".SF", ".RSA", ".DSA", ".EC")
    )


def _core_repack(
    input_apk: Path,
    output_apk: Path,
    replacements: dict[str, Path],
) -> dict[str, tuple[int, bytes]]:
    """Replace declared entries, preserving unrelated payloads and ZIP metadata.

    The final workflow always runs Android's zipalign after this intermediate
    repack, so stale alignment padding is removed here and recreated there.
    """
    changed: dict[str, tuple[int, bytes]] = {}
    output_apk.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{output_apk.name}.", suffix=".tmp", dir=output_apk.parent
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        with open_archive(input_apk) as source:
            infos = source.infolist()
            names = {info.filename for info in infos}
            missing = sorted(set(replacements) - names)
            if missing:
                raise PatchError(
                    "replacement target disappeared from APK: " + ", ".join(missing)
                )
            # Android APKs cannot use ZIP64, while Python otherwise starts
            # emitting it at 2 GiB even though classic ZIP fields reach 4 GiB.
            with classic_zip_writer(temporary) as destination:
                destination.comment = source.comment
                for info in infos:
                    if _is_v1_signature(info.filename):
                        continue
                    cloned = copy.copy(info)
                    cloned.extra = _strip_repack_extra_fields(info.extra)
                    cloned.CRC = 0
                    cloned.compress_size = 0
                    replacement = replacements.get(info.filename)
                    cloned.file_size = replacement.stat().st_size if replacement else info.file_size
                    with destination.open(cloned, "w", force_zip64=False) as target:
                        if replacement is not None:
                            with replacement.open("rb") as replacement_stream:
                                digest = hashlib.sha256()
                                while block := replacement_stream.read(1024 * 1024):
                                    target.write(block)
                                    digest.update(block)
                                changed[info.filename] = (info.compress_type, digest.digest())
                        else:
                            with source.open(info, "r") as original:
                                shutil.copyfileobj(original, target, length=1024 * 1024)
        os.replace(temporary, output_apk)
        return changed
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def classic_zip_writer(path: Path) -> Iterator[zipfile.ZipFile]:
    # zipfile consults a module global for classic offsets at close time.
    # Serialize all in-process writers that temporarily extend this limit.
    with _ZIP_WRITE_LOCK:
        previous = zipfile.ZIP64_LIMIT
        try:
            zipfile.ZIP64_LIMIT = MAX_ARCHIVE_BYTES
            with zipfile.ZipFile(path, "w", allowZip64=False) as archive:
                yield archive
        except zipfile.LargeZipFile as exc:
            raise PatchError("rebuilt APK would require ZIP64") from exc
        finally:
            zipfile.ZIP64_LIMIT = previous


def _write_plan(backend, plan, original_payloads):
    """Translate the planner's explicitly named edits into expected output fingerprints."""
    with _ZIP_WRITE_LOCK:
        written = backend._write_apk(plan, force=True, full_verify=False)
    if original_payloads is None:
        return {}
    expected = {
        plan.renamed_entries.get(name, name): fingerprint
        for name, fingerprint in original_payloads.items() if name not in plan.removed_entries
    }
    changed_names = {
        plan.renamed_entries.get(name, name)
        for name in plan.modified_entries.keys() | plan.replacement_files.keys()
        if name not in plan.removed_entries
    }
    if written.keys() != changed_names:
        raise PatchError("repacker fingerprints differ from the planned entry names")
    for original_name, data in plan.modified_entries.items():
        if original_name not in plan.removed_entries:
            name = plan.renamed_entries.get(original_name, original_name)
            if written[name] != (len(data), hashlib.sha256(data).hexdigest()):
                raise PatchError("repacked content differs from the planned asset transformation")
    # For external replacement files the writer hashes the source blocks as it
    # streams them into the ZIP. Verification hashes the final APK separately.
    for name, (_size, digest) in written.items():
        compression, _ = expected[name]
        expected[name] = (compression, bytes.fromhex(digest))
    return expected


def repack_apk(
    input_apk: Path, output_apk: Path, replacements: dict[str, Path], *,
    repo_root: Path | None = None,
    original_payloads: dict[str, tuple[int, bytes]] | None = None,
) -> dict[str, tuple[int, bytes]]:
    """Rebuild using the existing optional plan, falling back to declared core replacements."""
    output_apk = output_path(input_apk, output_apk, force=True)
    # Validate once before giving any optional parser access to untrusted members.
    with open_archive(input_apk):
        pass
    backend = None
    try:
        backend = _branding_backend(repo_root or Path(__file__).resolve().parents[2])
        plan = backend.analyze_apk(
            input_apk, output_apk, remove_branding=True,
            allow_no_runtime_patch=False, replace_entries=list(replacements.items()),
        )
        if not plan.detected and not plan.replacement_files:
            plan = _plain_plan(backend, input_apk, output_apk, replacements)
        return _write_plan(backend, plan, original_payloads)
    except Exception:
        # Optional matching has always been best effort. Keep strict core
        # target validation, signature stripping and final verification active.
        if backend is not None:
            try:
                plan = _plain_plan(backend, input_apk, output_apk, replacements)
                return _write_plan(backend, plan, original_payloads)
            except Exception:
                pass
    changed = _core_repack(input_apk, output_apk, replacements)
    return {**original_payloads, **changed} if original_payloads is not None else {}


def repack_with_optional_branding(
    repo_root: Path, input_apk: Path, output_apk: Path, replacements: dict[str, Path],
) -> None:
    """Compatibility entry point for existing repository scripts."""
    repack_apk(input_apk, output_apk, replacements, repo_root=repo_root)


def verify_zip(
    path: Path, *, full: bool = False, allow_signatures: bool = False, fingerprint: bool = False
) -> dict[str, tuple[int, bytes]]:
    """Optionally record compression and SHA-256 in the same pass as CRC validation."""
    payloads = {}
    with open_archive(path) as archive:
        if fingerprint:
            for entry in archive.infolist():
                try:
                    with archive.open(entry) as member:
                        digest = hashlib.file_digest(member, "sha256").digest()
                except zipfile.BadZipFile as exc:
                    raise PatchError(f"CRC verification failed for {entry.filename!r}") from exc
                if not _is_v1_signature(entry.filename):
                    payloads[entry.filename] = (entry.compress_type, digest)
        elif full:
            bad = archive.testzip()
            if bad:
                raise PatchError(f"CRC verification failed for {bad!r}")
        if not allow_signatures and any(_is_v1_signature(name) for name in archive.namelist()):
            raise PatchError("stale v1 signing records remain after repacking")
    return payloads
