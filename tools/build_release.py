"""Build a portable source ZIP from committed Git blobs, without third-party tooling."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = "src/android4x3/__init__.py"


def git(*args, input_data=None):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], input=input_data)


def committed_files(commit):
    """Return canonical blob contents, bypassing working-tree and archive filters."""
    entries = []
    for record in git("ls-tree", "-rz", "--full-tree", commit).split(b"\0"):
        if not record:
            continue
        metadata, path = record.split(b"\t", 1)
        mode, kind, oid = metadata.split()
        filename = path.decode("utf-8")
        if kind != b"blob" or mode not in {b"100644", b"100755"}:
            raise SystemExit(f"Unsupported source entry {filename}")
        entries.append((filename, int(mode, 8), oid))

    entries.sort()
    request = b"".join(oid + b"\n" for _, _, oid in entries)
    blobs = io.BytesIO(git("cat-file", "--batch", input_data=request))
    for filename, mode, expected_id in entries:
        oid, kind, length = blobs.readline().split()
        data = blobs.read(int(length))
        if oid != expected_id or kind != b"blob" or blobs.read(1) != b"\n":
            raise SystemExit(f"Invalid Git object response for {filename}")
        yield filename, mode, data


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
    with zipfile.ZipFile(archive, "w") as packed:
        for filename, mode, data in committed_files(commit):
            if filename.lower().endswith((".apk", ".apks", ".apkm", ".aab", ".xapk", ".obb",
                                          ".jks", ".p12", ".pfx", ".keystore", ".pem", ".key")):
                if filename != "demo/field-survey.apk":
                    raise SystemExit(f"Unexpected package or credential in source tree: {filename}")
            item = zipfile.ZipInfo(name + "/" + filename, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = mode << 16
            packed.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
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
