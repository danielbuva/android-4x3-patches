"""File-backed code ranges for display matchers in Android ARM64 shared objects."""
from __future__ import annotations

from dataclasses import dataclass
import struct

from .errors import PatchError


@dataclass(frozen=True)
class CodeRange:
    start: int
    end: int


def arm64_code_ranges(data: bytes | bytearray) -> list[CodeRange]:
    if len(data) < 64 or data[:7] != b"\x7fELF\x02\x01\x01":
        raise PatchError("expected a 64-bit little-endian ELF shared object")
    if struct.unpack_from("<HHI", data, 16) != (3, 183, 1):
        raise PatchError("expected an AArch64 shared object")
    table = struct.unpack_from("<Q", data, 32)[0]
    entry_size, count = struct.unpack_from("<HH", data, 54)
    if table < 64 or entry_size < 56 or table + count * entry_size > len(data):
        raise PatchError("invalid ELF program header table")

    ranges = []
    for index in range(count):
        kind, flags, offset, vaddr, _, size, mem_size, _ = struct.unpack_from(
            "<IIQQQQQQ", data, table + index * entry_size
        )
        if kind != 1:
            continue
        if offset + size > len(data) or mem_size < size:
            raise PatchError("ELF load segment exceeds file or memory bounds")
        if flags & 1 and size:
            if (vaddr - offset) % 4:
                raise PatchError("unaligned executable segment mapping")
            ranges.append(CodeRange(offset, offset + size))
    return ranges
