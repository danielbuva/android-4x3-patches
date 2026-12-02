import zipfile

import pytest

from android4x3 import apk
from android4x3.errors import PatchError


def test_expansion_budget_checked_before_decompression(tmp_path, monkeypatch, make_apk):
    path = make_apk(tmp_path / "fixture.apk")
    monkeypatch.setattr(apk, "MAX_EXPANDED_BYTES", 10)
    def unexpected_read(*args):
        pytest.fail("member was opened before enforcing archive budget")
    monkeypatch.setattr(zipfile.ZipFile, "open", unexpected_read)
    with pytest.raises(PatchError, match="expanded data"):
        apk.verify_zip(path, full=True, allow_signatures=True)


def test_directory_budget_checked_before_zipfile_allocates(tmp_path, monkeypatch, make_apk):
    path = make_apk(tmp_path / "fixture.apk")
    monkeypatch.setattr(apk, "MAX_DIRECTORY_BYTES", 10)
    with pytest.raises(PatchError, match="directory exceeds"):
        apk.inspect_apk(path)


def test_manifest_budget_applies_to_identification(tmp_path, monkeypatch, make_apk):
    path = make_apk(tmp_path / "fixture.apk")
    monkeypatch.setattr(apk, "MAX_MANIFEST_BYTES", 10)
    with pytest.raises(PatchError, match="manifest.xml exceeds|Manifest.xml exceeds"):
        apk.inspect_apk(path)


@pytest.mark.parametrize("name", ["assets/CON.txt", "assets/a.", "assets/name:stream", r"assets\folder\name"])
def test_platform_unsafe_extraction_is_rejected(tmp_path, make_apk, name):
    source = make_apk(tmp_path / "input.apk", entries=[(name, b"x", zipfile.ZIP_STORED)])
    with pytest.raises(PatchError, match="unsafe APK entry path"):
        apk.extract_entries(source, [name], tmp_path / "extracted")
