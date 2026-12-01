import errno
from concurrent.futures import ThreadPoolExecutor

import pytest

from android4x3 import output
from android4x3.errors import PatchError


def test_concurrent_first_publish_has_exactly_one_winner(tmp_path):
    target = tmp_path / "4×3 café.apk"
    sources = [tmp_path / f"input-{i}" for i in range(4)]
    for source in sources:
        source.write_bytes(source.name.encode() * 1024)

    def publish(source):
        try:
            output.publish_apk(source, target)
            return source
        except PatchError as exc:
            assert "output exists" in str(exc)
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        winners = [source for source in pool.map(publish, sources) if source]
    assert len(winners) == 1
    assert target.read_bytes() == winners[0].read_bytes()
    assert not list(tmp_path.glob(".android4x3-*"))


def test_interrupted_cross_volume_publish_preserves_old_output(tmp_path, monkeypatch):
    target = tmp_path / "output.apk"
    source = tmp_path / "verified.apk"
    target.write_bytes(b"older output")
    source.write_bytes(b"verified APK")

    def cross_volume(*args):
        raise OSError(errno.EXDEV, "different volumes")

    def interrupted_copy(_source, dest):
        dest.write_bytes(b"partial")
        raise KeyboardInterrupt

    monkeypatch.setattr(output.os, "link", cross_volume)
    monkeypatch.setattr(output.shutil, "copyfile", interrupted_copy)
    with pytest.raises(KeyboardInterrupt):
        output.publish_apk(source, target, force=True)
    assert target.read_bytes() == b"older output"
    assert source.read_bytes() == b"verified APK"
    assert not list(tmp_path.glob(".android4x3-*"))


def test_force_rejects_original_through_alias(tmp_path):
    source = tmp_path / "source.apk"
    source.write_bytes(b"user input")
    alias = tmp_path / "alias.apk"
    alias.hardlink_to(source)
    with pytest.raises(PatchError, match="paths must differ"):
        output.output_path(source, alias, force=True)
