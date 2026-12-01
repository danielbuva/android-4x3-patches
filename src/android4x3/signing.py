"""Android SDK tool discovery plus local, user-owned APK signing."""

from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .errors import PatchError


def _version_key(path: Path) -> tuple[int, ...]:
    values: list[int] = []
    for piece in path.name.replace("-", ".").split("."):
        try:
            values.append(int(piece))
        except ValueError:
            values.append(-1)
    return tuple(values)


def _sdk_roots() -> list[Path]:
    roots: list[Path] = []
    for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        if os.environ.get(key):
            roots.append(Path(os.environ[key]).expanduser())
    roots.extend(
        [
            Path.home() / "Library/Android/sdk",
            Path.home() / "Android/Sdk",
            Path.home() / "AppData/Local/Android/Sdk",
            Path("/opt/homebrew/share/android-commandlinetools"),
            Path("/usr/local/share/android-commandlinetools"),
        ]
    )
    sdkmanager = shutil.which("sdkmanager")
    if sdkmanager:
        resolved = Path(sdkmanager).resolve()
        # <sdk>/cmdline-tools/<version>/bin/sdkmanager
        if len(resolved.parents) >= 4:
            roots.append(resolved.parents[3])
    return list(dict.fromkeys(path.resolve() for path in roots if path.exists()))


def _executable_names(name: str, platform: str | None = None) -> tuple[str, ...]:
    if (platform or os.name) != "nt":
        return (name,)
    if name == "zipalign":
        return ("zipalign.exe", "zipalign")
    if name == "apksigner":
        return ("apksigner.bat", "apksigner")
    return (f"{name}.exe", f"{name}.bat", name)


def find_android_tool(name: str, *, platform: str | None = None) -> Path:
    executables = _executable_names(name, platform)
    for executable in executables:
        direct = shutil.which(executable)
        if direct:
            return Path(direct)
    candidates: list[Path] = []
    for root in _sdk_roots():
        build_tools = root / "build-tools"
        if build_tools.is_dir():
            for version in build_tools.iterdir():
                for executable in executables:
                    candidate = version / executable
                    if candidate.is_file():
                        candidates.append(candidate)
    if candidates:
        return sorted(candidates, key=lambda item: _version_key(item.parent), reverse=True)[0]
    raise PatchError(
        f"Android SDK tool '{name}' was not found. Install Android SDK Build Tools "
        "and set ANDROID_HOME/ANDROID_SDK_ROOT or add the tool to PATH."
    )


def find_java_tool(name: str) -> str | None:
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        executable = f"{name}.exe" if os.name == "nt" else name
        candidate = Path(java_home).expanduser() / "bin" / executable
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate.resolve())
    return shutil.which(name)


def _state_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    return base / "android-4x3-patches"


@contextmanager
def _identity_lock(state: Path):
    # An OS lock is released even if the first-run process is killed.
    path = state / ".identity.lock"
    if path.is_symlink():
        raise PatchError("signing lock path is a symbolic link")
    with path.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            if stream.tell() == 0:
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX)
        yield  # Closing the descriptor releases either platform's lock.


def protect_signing_files(output: Path, custom_key: Path | None) -> None:
    reserved = {
        _state_dir() / name for name in (
            "signing.p12", "signing-password.txt", "signing-key-password.txt",
            "signing.json", ".identity.lock",
        )
    }
    if custom_key is not None:
        reserved.add(custom_key.expanduser())
    if output.resolve() in {path.resolve() for path in reserved}:
        raise PatchError("output path belongs to a signing identity; choose a different APK filename")


def _secure_write(path: Path, text: str) -> None:
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=".credential-")
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _run(command: list[str], *, env: dict[str, str] | None = None, cwd: Path | None = None) -> str:
    # Use the SDK's Java entry point directly on Windows. This keeps APK paths
    # containing spaces or cmd.exe metacharacters out of the batch-file shell.
    if Path(command[0]).name.lower() in {"apksigner.bat", "apksigner.cmd"}:
        jar = Path(command[0]).parent / "lib" / "apksigner.jar"
        java = find_java_tool("java")
        if not java or not jar.is_file():
            raise PatchError("Windows apksigner requires Java on PATH and SDK lib/apksigner.jar")
        command = [java, "-jar", str(jar), *command[1:]]
    completed = subprocess.run(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        cwd=cwd,
        check=False,
    )
    if completed.returncode:
        safe = ["<secret>" if "ANDROID4X3" in part else part for part in command]
        detail = completed.stdout.strip()
        for key in ("ANDROID4X3_KEYSTORE_PASSWORD", "ANDROID4X3_KEY_PASSWORD"):
            secret = os.environ.get(key)
            if secret:
                detail = detail.replace(secret, "<secret>")
        raise PatchError(f"command failed: {' '.join(safe)}\n{detail[-3000:]}")
    return completed.stdout


def ensure_keystore(custom: Path | None = None) -> tuple[Path, str, Path, Path]:
    """Return keystore, alias, and separate password files; generate defaults once."""
    if custom is not None:
        raise PatchError("custom keystores are handled by sign_apk")
    state = _state_dir()
    if state.is_symlink():
        raise PatchError("signing state must be a private directory, not a symbolic link")
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name != "nt":
        os.chmod(state, 0o700)
    with _identity_lock(state):
        return _load_or_generate_identity(state)


def _load_or_generate_identity(state: Path) -> tuple[Path, str, Path, Path]:
    password_file = state / "signing-password.txt"
    key_password_file = state / "signing-key-password.txt"
    metadata_file = state / "signing.json"
    keystore = state / "signing.p12"
    alias = "android4x3"

    for path in (password_file, key_password_file, keystore, metadata_file):
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise PatchError(f"invalid local signing identity file: {path.name}")
    if keystore.exists() and not (password_file.exists() and key_password_file.exists()):
        raise PatchError("existing signing key is missing its password file; restore your signing-state backup")
    if not password_file.exists():
        _secure_write(password_file, secrets.token_urlsafe(32) + "\n")
    if not key_password_file.exists():
        _secure_write(key_password_file, password_file.read_text(encoding="utf-8"))
    if not keystore.exists():
        keytool = find_java_tool("keytool")
        if not keytool:
            raise PatchError("keytool was not found; install a JDK (Java 17 or newer recommended)")
        # Give keytool a fresh path. A failed key generation cannot publish a
        # partial identity. Relative arguments also handle Unicode Windows homes.
        with tempfile.TemporaryDirectory(dir=state, prefix=".keygen-") as directory:
            work = Path(directory)
            pending = work / keystore.name
            _run(
                [
                    keytool, "-genkeypair", "-storetype", "PKCS12", "-keystore", keystore.name,
                    "-alias", alias, "-keyalg", "RSA", "-keysize", "3072", "-validity", "10000",
                    "-dname", "CN=Android 4x3 Patcher", "-storepass:file",
                    os.path.relpath(password_file, work), "-keypass:file",
                    os.path.relpath(key_password_file, work), "-noprompt",
                ],
                cwd=work,
            )
            if os.name != "nt":
                pending.chmod(0o600)
            os.replace(pending, keystore)
    if not metadata_file.exists():
        _secure_write(metadata_file, json.dumps({"alias": alias, "format": "PKCS12"}, indent=2) + "\n")
    return keystore, alias, password_file, key_password_file


def align_apk(unsigned: Path, aligned: Path) -> None:
    zipalign = find_android_tool("zipalign")
    _run([str(zipalign), "-f", "-P", "16", "4", str(unsigned), str(aligned)])
    verify_alignment(aligned)


def verify_alignment(apk: Path) -> None:
    zipalign = find_android_tool("zipalign")
    _run([str(zipalign), "-c", "-P", "16", "4", str(apk)])


def sign_apk(aligned: Path, signed: Path, custom_keystore: Path | None = None) -> None:
    apksigner = find_android_tool("apksigner")
    if custom_keystore is None:
        keystore, alias, password_file, key_password_file = ensure_keystore()
        _sign_with_files(
            apksigner, aligned, signed, keystore, alias, password_file, key_password_file
        )
    else:
        keystore = custom_keystore.expanduser().resolve()
        if not keystore.is_file():
            raise PatchError(f"custom keystore does not exist: {keystore}")
        password = os.environ.get("ANDROID4X3_KEYSTORE_PASSWORD")
        if not password:
            raise PatchError(
                "ANDROID4X3_KEYSTORE_PASSWORD must be set when --keystore is used"
            )
        alias = os.environ.get("ANDROID4X3_KEY_ALIAS", "android4x3")
        key_password = os.environ.get("ANDROID4X3_KEY_PASSWORD", password)
        with tempfile.TemporaryDirectory(prefix="android-4x3-signing-") as temporary:
            password_file = Path(temporary) / "store-password.txt"
            key_password_file = Path(temporary) / "key-password.txt"
            _secure_write(password_file, password + "\n")
            _secure_write(key_password_file, key_password + "\n")
            _sign_with_files(
                apksigner,
                aligned,
                signed,
                keystore,
                alias,
                password_file,
                key_password_file,
            )
    if os.name == "nt":
        _run([str(apksigner), "verify", "--verbose", "--print-certs", signed.name], cwd=signed.parent)
    else:
        _run([str(apksigner), "verify", "--verbose", "--print-certs", str(signed)])


def _sign_with_files(
    apksigner: Path,
    aligned: Path,
    signed: Path,
    keystore: Path,
    alias: str,
    password_file: Path,
    key_password_file: Path,
) -> None:
    # Java 17's Windows launcher cannot round-trip arbitrary Unicode argv.
    # Pass the Unicode working directory through CreateProcessW and use relative
    # credential paths, so non-ANSI user/profile names never enter Java's argv.
    cwd = keystore.parent.resolve() if os.name == "nt" else None
    def argument(path: Path) -> str:
        if cwd is not None:
            try:
                return os.path.relpath(path.resolve(), cwd)
            except ValueError:  # A different Windows drive requires an absolute path.
                pass
        return str(path)
    _run(
        [
            str(apksigner),
            "sign",
            "--ks",
            argument(keystore),
            "--ks-key-alias",
            alias,
            "--ks-pass",
            f"file:{argument(password_file)}",
            "--key-pass",
            f"file:{argument(key_password_file)}",
            "--alignment-preserved",
            "true",
            "--out",
            argument(signed),
            argument(aligned),
        ],
        **({"cwd": cwd} if cwd is not None else {}),
    )
