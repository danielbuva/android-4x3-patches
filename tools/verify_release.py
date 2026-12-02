"""Verify a rebuilt archive and run its public entry points in an isolated interpreter."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from build_release import build


def verify(revision, output, release):
    archive = build(revision, output, release=release)
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    with tempfile.TemporaryDirectory(prefix="android4x3-release-") as name:
        temporary = Path(name)
        rebuilt = build(revision, temporary / "rebuilt", release=release)
        with rebuilt.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise SystemExit("Two builds produced different archive bytes.")
        with zipfile.ZipFile(archive) as source:
            source.extractall(temporary)
        root = temporary / archive.stem
        child = [sys.executable, "-I", "-S"]
        # The basic registry and demo inspection must work without installed Python packages.
        listed = subprocess.check_output(child + ["patch.py", "--list-games", "--json"], cwd=root)
        if not json.loads(listed):
            raise SystemExit("Packaged registry is empty.")
        result = subprocess.check_output(child + ["patch.py", "--check", "--json", "demo/field-survey.apk"], cwd=root)
        if json.loads(result).get("state") != "original":
            raise SystemExit("Packaged demo failed the original-target check.")
        subprocess.run(child + ["gui.py", "--help"], cwd=root, check=True, stdout=subprocess.PIPE)
    print(f"Verified {archive.name} ({archive.stat().st_size} bytes, SHA-256 {digest})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--out", type=Path, default=Path("dist"))
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    verify(args.ref, args.out, args.release)
