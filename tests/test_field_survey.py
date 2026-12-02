"""Exercise the public CLI with the redistributable, runnable Android example."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import pytest

from android4x3.errors import PatchError
from android4x3.registry import Registry
from android4x3.signing import find_android_tool, verify_alignment

ROOT = Path(__file__).resolve().parents[1]
APK = ROOT / "demo/field-survey.apk"
ENTRY = "assets/viewport.css"


def cli(*args, state):
    env = dict(os.environ, XDG_DATA_HOME=str(state), LOCALAPPDATA=str(state), PYTHONUTF8="1")
    result = subprocess.run(
        [sys.executable, str(ROOT / "patch.py"), "--json", *map(str, args)],
        capture_output=True, encoding="utf-8", env=env, check=False,
    )
    assert result.stdout, result.stderr
    return result.returncode, json.loads(result.stdout)


def test_demo_uses_checked_in_assets(tmp_path):
    with zipfile.ZipFile(APK) as apk:
        assert apk.read("classes.dex").startswith(b"dex\n")
        assert apk.read("AndroidManifest.xml").startswith(b"\x03\x00")
        for name in ("scene.html", "viewport.css"):
            assert apk.read("assets/" + name) == (ROOT / "demo/assets" / name).read_bytes()
    code, info = cli("--check", APK, state=tmp_path)
    assert code == 0
    assert (info["package"], info["version_name"], info["version_code"]) == (
        "org.android4x3.fieldsurvey", "1.0", 1,
    )
    assert [t["state"] for t in info["targets"]] == ["original", "original"]
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("profile", "expected"), [
    (b"--camera-height: 359px;", "unsupported"),
    (b"--camera-height: 360px; --camera-height: 360px;", "ambiguous"),
    (b"", "unsupported"),
    (b"--unknown: 360px;", "unsupported"),
])
def test_demo_rejects_unknown_or_duplicate_layout(profile, expected, tmp_path):
    source = tmp_path / "unexpected.apk"
    output = tmp_path / "never published.apk"
    with zipfile.ZipFile(APK) as original, zipfile.ZipFile(source, "w") as apk:
        for info in original.infolist():
            data = original.read(info)
            if info.filename == ENTRY:
                data = data.replace(b"--camera-height: 360px;", profile)
            apk.writestr(info, data)
    before = source.read_bytes()
    code, rejection = cli(source, "-o", output, state=tmp_path)
    assert code == 2 and rejection["state"] == expected
    assert not output.exists()
    assert source.read_bytes() == before


def test_semantic_profile_order_and_repeat_application(tmp_path):
    registry = Registry(ROOT / "games")
    adapter = registry.module(registry.by_id["demo-field-survey"])
    path = tmp_path / "viewport.css"
    path.write_bytes(
        b"/* Field Survey viewport v1 */ :root {--hud-y:398px;\n"
        b"--camera-height:360px;--camera-top:60px;}"
    )
    extracted = {ENTRY: path}
    assert adapter.probe(extracted)["state"] == "original"
    changed = adapter.apply(extracted, tmp_path / "out")
    assert adapter.probe(changed)["state"] == "patched"
    assert adapter.apply(changed, tmp_path / "another") == {}
    assert path.read_bytes().endswith(b"60px;}")


def test_demo_signed_workflow(tmp_path):
    try:
        signer = find_android_tool("apksigner")
        find_android_tool("zipalign")
        if not (shutil.which("java") and shutil.which("keytool")):
            raise PatchError("JDK unavailable")
    except PatchError as error:
        if os.environ.get("ANDROID4X3_REQUIRE_NATIVE_TESTS") == "1":
            pytest.fail(str(error))
        pytest.skip(str(error))

    source = tmp_path / "Sondé 16x9.apk"
    output = tmp_path / "Sondé 4x3.apk"
    shutil.copyfile(APK, source)
    digest = hashlib.sha256(source.read_bytes()).digest()
    code, result = cli(source, "-o", output, state=tmp_path / "keys")
    assert code == 0, result
    assert result["signed"] and result["post_state"] == "patched"
    assert hashlib.sha256(source.read_bytes()).digest() == digest
    code, checked = cli("--check", output, state=tmp_path / "keys")
    assert code == 0 and checked["state"] == "patched"
    assert [t["state"] for t in checked["targets"]] == ["patched", "patched"]
    verify_alignment(output)
    # Relative names keep non-ASCII paths out of the Windows Java launcher.
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(output) as patched:
        for name in original.namelist():
            if name != ENTRY:
                assert original.read(name) == patched.read(name)
    shutil.copyfile(output, tmp_path / "verified.apk")
    verify_command = [str(signer)]
    if signer.suffix.lower() == ".bat":
        verify_command = ["java", "-jar", str(signer.parent / "lib/apksigner.jar")]
    verified = subprocess.run(
        [*verify_command, "verify", "--verbose", "verified.apk"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert verified.returncode == 0, verified.stderr
    assert "Verified using v2 scheme (APK Signature Scheme v2): true" in verified.stdout


def test_demo_apk_rebuild_matches_committed_fixture(tmp_path):
    spec = importlib.util.spec_from_file_location("field_survey_builder", ROOT / "demo/build.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    try:
        builder.sdk_root()
        if not (shutil.which("java") and shutil.which("javac")):
            raise ValueError("A JDK with javac is needed to rebuild Field Survey.")
    except ValueError as error:
        if os.environ.get("ANDROID4X3_REQUIRE_NATIVE_TESTS") == "1":
            pytest.fail(str(error))
        pytest.skip(str(error))
    copy = tmp_path / "reproduced.apk"
    builder.build(copy)
    assert copy.read_bytes() == APK.read_bytes()
