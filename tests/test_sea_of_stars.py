"""Synthetic ARM64 program headers and a compiler-independent display signature."""
import struct
from pathlib import Path

from android4x3.registry import Registry


def test_sea_of_stars_requires_unique_instructions_in_executable_memory(tmp_path):
    registry = Registry(Path(__file__).resolve().parents[1] / "games")
    module = registry.module(registry.by_id["sea-of-stars"])
    path = tmp_path / "synthetic.so"
    data = bytearray(768)
    data[:7] = b"\x7fELF\x02\x01\x01"
    struct.pack_into("<HHIQQQIHHHHHH", data, 16, 3, 183, 1, 0, 64, 0, 0, 64, 56, 1, 64, 0, 0)
    struct.pack_into("<IIQQQQQQ", data, 64, 1, 5, 256, 4096, 4096, 256, 256, 4096)
    pattern = module._NATIVE_OLD_A + bytes(4) + module._NATIVE_OLD_B
    data[520:532] = pattern
    path.write_bytes(data)
    assert module._native_state(path) == ("unsupported", -1)
    data[304:316] = pattern
    path.write_bytes(data)
    assert module._native_state(path) == ("original", 304)
    output = tmp_path / "patched.so"
    module._patch_native(path, 304, output)
    assert module._native_state(output) == ("patched", 304)
    assert output.read_bytes()[520:532] == pattern
    data[400:412] = pattern
    path.write_bytes(data)
    assert module._native_state(path) == ("ambiguous", -1)
