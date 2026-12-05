"""Exercise the nested APK patch workflow using synthetic binary members."""

import hashlib
import struct
import zipfile
import zlib
from pathlib import Path

import pytest

from android4x3.errors import PatchError
from android4x3.registry import Registry


def digests(original, patched):
    return hashlib.sha256(original).hexdigest(), hashlib.sha256(patched).hexdigest()


@pytest.fixture
def fixture(tmp_path, monkeypatch):
    registry = Registry(Path(__file__).resolve().parents[1] / "games")
    module = registry.module(registry.by_id["mina-the-hollower"])

    engine = bytearray(256)
    engine[:8] = bytes.fromhex("cffaedfe0c000001")
    bridge = bytearray(256)
    bridge[:7] = bytes.fromhex("7f454c46020101")
    struct.pack_into("<HHIQQQIHHHHHH", bridge, 16, 3, 183, 1, 0, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    struct.pack_into("<IIQQQQQQ", bridge, 64, 1, 5, 128, 4096, 0, 128, 128, 4096)
    startup = bytearray(96)
    startup[:8] = b"dex\n035\x00"
    startup[48:54] = bytes.fromhex("77016a032b00")
    new_startup = bytearray(startup)
    new_startup[48:54] = bytes(6)
    new_startup[12:32] = hashlib.sha1(new_startup[32:]).digest()
    struct.pack_into("<I", new_startup, 8, zlib.adler32(new_startup[12:]))

    monkeypatch.setattr(module, "GAME_EDITS", ((140, 0, 1),))
    monkeypatch.setattr(module, "BRIDGE_EDITS", ((140, 0, 2),))
    old_fit = b"Fit 16:9\x00"
    new_fit = b"Fit 4:3\x00\x00"
    fit_offset = 220
    bridge[fit_offset:fit_offset + len(old_fit)] = old_fit
    monkeypatch.setattr(module, "BRIDGE_FIT_LABEL", (fit_offset, old_fit, new_fit))
    new_bridge = bytearray(module._apply_words(bridge, module.BRIDGE_EDITS))
    new_bridge[fit_offset:fit_offset + len(new_fit)] = new_fit
    monkeypatch.setattr(module, "STARTUP_CALL", 48)
    for key, before, after in (
        ("GAME", engine, module._apply_words(engine, module.GAME_EDITS)),
        ("BRIDGE", bridge, new_bridge),
        ("STARTUP", startup, new_startup),
    ):
        monkeypatch.setattr(module, f"{key}_SIZE", len(before))
        monkeypatch.setattr(module, f"{key}_DIGESTS", digests(before, after))

    data_path = tmp_path / "data 中.zip"
    with zipfile.ZipFile(data_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(module.GAME, engine)
        archive.writestr("files/untouched", b"unrelated payload")
    bridge_path = tmp_path / "renderer.so"
    bridge_path.write_bytes(bridge)
    startup_path = tmp_path / "activity.dex"
    startup_path.write_bytes(startup)
    return module, {module.DATA: data_path, module.BRIDGE: bridge_path, module.STARTUP: startup_path}


def test_apply_rebuild_and_repeat(fixture, tmp_path):
    module, inputs = fixture
    original_hashes = {key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in inputs.items()}
    assert module.probe(inputs)["state"] == "original"
    patched = module.apply(inputs, tmp_path / "patched 中")
    assert module.probe(patched)["state"] == "patched"
    assert module.apply(patched, tmp_path / "unused") == {}
    with zipfile.ZipFile(patched[module.DATA]) as archive:
        assert archive.read("files/untouched") == b"unrelated payload"
    assert {key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in inputs.items()} == original_hashes

    mixed = {**inputs, module.BRIDGE: patched[module.BRIDGE]}
    assert "disagree" in module.probe(mixed)["detail"]
    with pytest.raises(PatchError, match="disagree"):
        module.apply(mixed, tmp_path / "unused")
    assert not (tmp_path / "unused").exists()


def test_rejects_truncated_nested_archive(fixture):
    module, inputs = fixture
    inputs[module.DATA].write_bytes(b"broken")
    assert module.probe(inputs)["state"] == "unsupported"
