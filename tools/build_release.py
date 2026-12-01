"""Build a portable source ZIP from committed Git blobs, without third-party tooling."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = "src/android4x3/__init__.py"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def build(revision: str, out: Path, *, release=False):
    commit = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    source = git("show", f"{commit}:{VERSION_FILE}").decode()
    version = re.search(r'^__version__ = "(\d+\.\d+\.\d+)"$', source, re.M)
    if not version:
        raise SystemExit("Missing semantic version in " + VERSION_FILE)
    version = version.group(1)
    if release:
        if revision != "v" + version or git("rev-parse", f"refs/tags/v{version}^{{commit}}").decode().strip() != commit:
            raise SystemExit(f"Release requires a v{version} tag at the selected commit.")
    else:
        version += "-dev." + commit[:12]
    name = f"android-4x3-patches-{version}"
    out.mkdir(parents=True, exist_ok=True)
    archive = out / (name + ".zip")
    # git archive reads canonical line endings/modes from the tree even on Windows.
    # A source release excludes local outputs, APKs, caches and signing credentials.
    source_tar = git("archive", "--format=tar", commit)
    with tarfile.open(fileobj=io.BytesIO(source_tar), mode="r:") as source_tree, \
            zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as packed:
        for member in sorted(source_tree.getmembers(), key=lambda item: item.name):
            if member.isdir():
                continue
            if not member.isfile():
                raise SystemExit(f"Unsupported source entry {member.name}")
            if member.name.lower().endswith((".apk", ".apks", ".apkm", ".aab", ".xapk", ".obb",
                                              ".jks", ".p12", ".pfx", ".keystore", ".pem", ".key")):
                if member.name != "demo/field-survey.apk":
                    raise SystemExit(f"Unexpected package or credential in source tree: {member.name}")
            item = zipfile.ZipInfo(name + "/" + member.name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            mode = 0o755 if member.mode & 0o111 else 0o644
            item.external_attr = (0o100000 | mode) << 16
            packed.writestr(item, source_tree.extractfile(member).read(),
                            compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    provenance = dict(version=version, source_commit=commit, artifact=archive.name,
                      sha256=digest, format="portable-python-source", signing="unsigned")
    (out / "provenance.json").write_bytes((json.dumps(provenance, indent=2) + "\n").encode())
    (out / "SHA256SUMS").write_bytes(f"{digest}  {archive.name}\n".encode())
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    parser.add_argument("--release", action="store_true", help="require a matching version tag")
    args = parser.parse_args()
    print(build(args.ref, args.out, release=args.release))
