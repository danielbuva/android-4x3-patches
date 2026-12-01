"""Local discovery for the selected adapter and operation. Never installs software."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from importlib import metadata, util
from pathlib import Path

from .errors import PatchError
from .gamemaker import find_undertale_mod_cli
from .signing import _state_dir, find_android_tool, find_java_tool

SDK = "https://developer.android.com/tools/releases/build-tools"
JDK = "https://adoptium.net/temurin/releases/"
UMT = "https://github.com/UnderminersTeam/UndertaleModTool/releases"
GDRE = "https://github.com/GDRETools/gdsdecomp/releases/tag/v2.6.4"
FFMPEG = "https://ffmpeg.org/download.html"
MONO_ENTRY = "assets/bin/Data/Managed/Assembly-CSharp.dll"
PACKAGES = {
    "unitypy": ("UnityPy", "UnityPy"),
    "pillow": ("Pillow", "PIL"),
    "lz4": ("lz4", "lz4"),
    "dnfile-mono": ("dnfile", "dnfile"),
    "dncil-mono": ("dncil", "dncil"),
}


def discover_gdre() -> str | None:
    candidates = [os.environ.get("GDRE_TOOLS")]
    candidates.extend(shutil.which(name) for name in (
        "gdre_tools", "gdre_tools.x86_64", "gdre_tools.arm64", "gdre_tools.aarch64"
    ))
    if sys.platform == "darwin":
        for root in (Path("/Applications"), Path.home() / "Applications"):
            candidates.append(str(root / "Godot RE Tools.app/Contents/MacOS/Godot RE Tools"))
    for value in candidates:
        if value:
            path = Path(value).expanduser()
            if path.is_file() and os.access(path, os.X_OK):
                return str(path.resolve())
    return None


def _row(key, name, found, detail, guidance, url, conditional=False):
    return dict(id=key, name=name, found=bool(found), detail=detail,
                guidance=guidance, url=url, conditional=conditional)


def _probe(command):
    try:
        run = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             timeout=8, text=True, errors="replace", check=False)
        return run.returncode, run.stdout
    except (OSError, subprocess.TimeoutExpired):
        return -1, ""


@lru_cache(maxsize=8)
def _gdre_probe(path, modified_ns):
    # The upstream 2.6.4 version query returns 1 on Linux and macOS.
    code, output = _probe([path, "--headless", "--gdre-version"])
    version = re.search(r"Godot RE Tools v(\d+)\.(\d+)\.(\d+)", output)
    ready = code in (0, 1) and version is not None and tuple(map(int, version.groups())) >= (2, 6, 4)
    return ready, f"{path} ({version.group(0) if version else 'version could not be verified'})"


def _gdre_version(path):
    return _gdre_probe(path, Path(path).stat().st_mtime_ns)


def require_gdre():
    path = discover_gdre()
    ready, detail = _gdre_version(path) if path else (False, "Executable not found")
    if not ready:
        raise ValueError(f"Install GDRE Tools 2.6.4+ and set GDRE_TOOLS to its executable. {detail}")
    return path


def _sdk(name):
    guidance = 'Install Android SDK Build Tools 36.0.0 with SDK Manager and set ANDROID_HOME to the SDK. Put the current build-tools version directory ahead of older tools on PATH.'
    try:
        executable = find_android_tool(name)
    except PatchError as exc:
        return _row(name, name, False, str(exc), guidance, SDK)
    if name == "zipalign":
        # zipalign prints usage and returns nonzero without operands.
        _, output = _probe([str(executable)])
        ready = "-P" in output
        needed = "16 KiB alignment (-P)"
    else:
        java = find_java_tool("java")
        if executable.suffix.lower() == ".bat":
            command = [java or "java", "-jar", str(executable.parent / "lib/apksigner.jar")]
        else:
            command = [str(executable)]
        code, output = _probe(command + ["sign", "--help"])
        ready = code == 0 and "--alignment-preserved" in output
        needed = "sign --alignment-preserved and a working Java runtime"
    detail = str(executable) if ready else f"{executable} could not confirm support for {needed}"
    return _row(name, name, ready, detail, guidance, SDK)


def _tool(key):
    if key in {"zipalign", "apksigner"}:
        return _sdk(key)
    if key in {"java", "keytool"}:
        path = find_java_tool(key)
        code, output = _probe([path, "-version" if key == "java" else "-help"]) if path else (-1, "")
        ready = code == 0
        detail = str(path or "Missing from PATH")
        if path and not ready:
            detail += " could not start"
        if key == "java" and ready:
            match = re.search(r'version "([^"]+)"', output)
            if match:
                detail += " (" + match[1] + ")"
        return _row(key, key, ready, detail,
                    "Install a JDK (17 tested) and set JAVA_HOME or place its bin directory on PATH.", JDK)
    if key == "undertalemodcli":
        path = find_undertale_mod_cli()
        detail = str(path or "CLI not found")
        ready = False
        if path:
            code, output = _probe([str(path), "load", "--help"])
            ready = code == 0 and "--scripts" in output and "--output" in output
            if not ready:
                detail += " could not confirm load --scripts and --output"
        return _row(key, "UndertaleModCli", ready, detail,
                    "Extract the CLI for your OS and set ANDROID_4X3_UMT to its executable.", UMT)
    if key == "gdre":
        path = discover_gdre()
        ready, detail = _gdre_version(path) if path else (False, "Executable not found")
        return _row(key, "GDRE Tools", ready, detail,
                    "Extract the 2.6.4 release for your OS and set GDRE_TOOLS to the executable.", GDRE)
    if key in {"ffmpeg", "ffprobe"}:
        path = shutil.which(key)
        ready = bool(path)
        detail = str(path or "Missing from PATH")
        if path and key == "ffprobe":
            code, output = _probe([path, "-version"])
            ready = code == 0 and output.startswith("ffprobe version")
            if not ready:
                detail += " could not start ffprobe"
        if path and key == "ffmpeg":
            code, output = _probe([path, "-hide_banner", "-encoders"])
            ready = code == 0 and re.search(r"^\s*V\S*\s+libx264\s", output, re.M) is not None
            if not ready:
                detail += " could not confirm the libx264 encoder"
        return _row(key, key, ready, detail,
                    "Install FFmpeg with ffprobe and the libx264 encoder on PATH.", FFMPEG)
    raise PatchError(f"unknown registry dependency {key!r}")


def diagnose(game=None, *, check_only=False, unsigned=False, custom_key=False, entries=None):
    """Return actionable rows for this interpreter. Optional Mono rows need an APK to resolve."""
    rows = [_row("python", "Python", sys.version_info >= (3, 11),
                 f"{sys.version.split()[0]} ({sys.executable})",
                 "Use Python 3.11 or newer.", "https://www.python.org/downloads/")]
    requirements = game.dependencies if game else ()
    for key in requirements:
        if key == "ffmpeg" and check_only:
            continue  # Only ffprobe reads the dimensions during detection.
        if key not in PACKAGES:
            rows.append(_tool(key))
            continue
        mono = key.endswith("-mono")
        if mono and entries is not None and MONO_ENTRY not in entries:
            continue
        package, module = PACKAGES[key]
        found = util.find_spec(module) is not None
        try:
            version = metadata.version(package) if found else "Package missing"
        except metadata.PackageNotFoundError:
            version = "Import available, version unknown"
        if mono and entries is None:
            version += " (Mono builds only)"
        guidance = (f"Activate the patcher's Python environment, then run "
                    f"python -m pip install -c requirements.txt {package} from the project directory.")
        rows.append(_row(key, package, found, version, guidance, f"https://pypi.org/project/{package}/",
                         conditional=mono and entries is None))
    if not check_only:
        rows.append(_tool("zipalign"))
        if not unsigned:
            rows.extend((_tool("java"), _tool("apksigner")))
            if not custom_key and not (_state_dir() / "signing.p12").is_file():
                rows.append(_tool("keytool"))
    return rows


def doctor(registry, game_id, *, json_output=False, check_only=False, unsigned=False, custom_key=False):
    game = registry.by_id.get(game_id) if game_id else None
    if game_id and game is None:
        raise PatchError(f"unknown game id: {game_id}. Use --list-games to list IDs.")
    rows = diagnose(game, check_only=check_only, unsigned=unsigned, custom_key=custom_key)
    ready = all(row["found"] or row["conditional"] for row in rows)
    if json_output:
        print(json.dumps(dict(game_id=game_id, ready=ready, dependencies=rows), indent=2))
    else:
        scope = game.display_name if game else "Shared tools (add --game ID for adapter requirements)"
        print(scope)
        for row in rows:
            status = "Found" if row["found"] else ("Conditional" if row["conditional"] else "Missing")
            print(f"  {status:<11} {row['name']}  {row['detail']}")
            if not row["found"]:
                print(f"              {row['guidance']}\n              {row['url']}")
    return 0 if ready else 2
