import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_gdre_download_verification_precedes_extraction(tmp_path):
    spec = importlib.util.spec_from_file_location("ci_gdre", ROOT / "tools/ci_install_gdre.py")
    installer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(installer)
    archive = tmp_path / "gdre.zip"
    archive.write_bytes(b"test asset")
    installer.verify_download(archive, hashlib.sha256(archive.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        installer.verify_download(archive, "0" * 64)


def test_release_matches_committed_tree_and_rebuilds_identically(tmp_path):
    if not (ROOT / ".git").exists():
        pytest.skip("Building a release requires a Git checkout")
    command = [sys.executable, str(ROOT / "tools/build_release.py"), "--out", str(tmp_path)]
    archive = Path(subprocess.check_output(command, text=True).strip())
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert json.loads((tmp_path / "provenance.json").read_text())["sha256"] == digest
    assert (tmp_path / "SHA256SUMS").read_text() == f"{digest}  {archive.name}\n"
    with ZipFile(archive) as packed:
        root = archive.stem + "/"
        assert packed.testzip() is None
        for name in ["LICENSE", "THIRD_PARTY_NOTICES.md", "patch.py", "patch.sh"]:
            assert packed.read(root + name) == subprocess.check_output(
                ["git", "-C", str(ROOT), "show", "HEAD:" + name])
    # Windows Git commonly exports CRLF even from a pristine checkout.
    # Release files must come from blob contents under either configuration.
    for setting in ("true", "false"):
        env = {**os.environ, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.autocrlf",
               "GIT_CONFIG_VALUE_0": setting}
        subprocess.run(command, check=True, env=env)
        assert hashlib.sha256(archive.read_bytes()).hexdigest() == digest
