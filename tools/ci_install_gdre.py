"""Install the upstream native test dependency into a private CI work directory."""
from __future__ import annotations

import hashlib
import os
import platform
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

VERSION = "2.6.4"
# SHA-256 of the exact assets, as published by GitHub's upstream release API.
ASSETS = {
    "Darwin": ("macos", "a76051666f1a54333fb86de856ed12232077c73711662cd838044f7c3c4c51eb"),
    "Linux": ("linux", "eda8cb09e64a060728fa371aa80ae148d3c5584a7de2f553699936daa84e7b4e"),
    "Windows": ("windows", "62e06406a08da639e81afb14dcb071beb738be275469e8e980516957b5ebec47"),
}


def verify_download(path: Path, expected: str) -> None:
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"GDRE SHA-256 mismatch: expected {expected}, received {actual}")


def main():
    system = platform.system()
    if system not in ASSETS:
        raise SystemExit(f"No pinned GDRE test download for {system}.")
    suffix, expected = ASSETS[system]
    root = Path(tempfile.mkdtemp(prefix="GDRE tools ", dir=os.environ["RUNNER_TEMP"]))
    filename = f"GDRE_tools-v{VERSION}-{suffix}.zip"
    url = f"https://github.com/GDRETools/gdsdecomp/releases/download/v{VERSION}/{filename}"
    archive = root / filename
    with urllib.request.urlopen(url, timeout=90) as response, archive.open("xb") as dest:
        shutil.copyfileobj(response, dest)
    verify_download(archive, expected)
    with zipfile.ZipFile(archive) as packed:
        packed.extractall(root)
    if system == "Darwin":
        executable = root / "Godot RE Tools.app/Contents/MacOS/Godot RE Tools"
    elif system == "Linux":
        candidates = sorted(root.rglob("*x86_64"))
        executable = next((p for p in candidates if p.is_file()), None)
    else:
        candidates = sorted(root.rglob("*.exe"))
        executable = next((p for p in candidates if p.name.lower().endswith("console.exe")),
                          next((p for p in candidates if "gdre" in p.name.lower()), None))
    if executable is None or not executable.is_file():
        raise RuntimeError("GDRE executable not found in verified release archive")
    if system != "Windows":
        executable.chmod(0o700)
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as stream:
        stream.write(f"GDRE_TOOLS={executable}\n")
    print(f"Verified GDRE {VERSION} for {system} ({expected})")


if __name__ == "__main__":
    main()
