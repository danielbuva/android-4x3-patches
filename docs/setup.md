# Install the tools for one game

Unpack the portable source ZIP into a normal directory, or use a Git checkout. Open a terminal in that directory. The core utility and Field Survey compatibility check use Python 3.11 or later. The GUI also needs Tk. Python's Windows and macOS installers offer Tk. On Linux, install the Tk binding for your interpreter, such as Ubuntu's `python3-tk`. Confirm with `python -m tkinter`. [Python downloads](https://www.python.org/downloads/) · [Tk installation check](https://docs.python.org/3/library/tkinter.html)

```sh
python gui.py
python patch.py --check demo/field-survey.apk
python patch.py --list-games --json
python patch.py --doctor --game hollow-knight
```

Substitute `python3` on macOS/Linux or `py -3` on Windows if necessary. Use the `id` returned by the list command for `--game`. Add `--check` to the doctor command to see just the inspection dependencies. Use `--json` in automation. A missing required dependency returns status 2. Hollow Knight's extra managed-code packages apply to its Mono build.

## Python packages

Use a virtual environment if the selected game needs Python packages. The diagnostic prints an installation command for each missing package. For example, in a checkout with the supplied `requirements.txt`:

```sh
python -m venv .venv
# POSIX
.venv/bin/python -m pip install -c requirements.txt UnityPy
.venv/bin/python gui.py

# Windows (Command Prompt or PowerShell)
.\.venv\Scripts\python.exe -m pip install -c requirements.txt UnityPy
.\.venv\Scripts\python.exe gui.py
```

The constraints file pins direct package versions. Pip also installs that package's upstream dependencies. Installing `-r requirements.txt` remains available for maintainers working on every adapter. For file drops on Tk installations without native drop support, the optional `requirements-drop.txt` pins the tkinterdnd2 wheel by SHA-256. The file picker works without it.

## APK rebuilding and signing

1. Install Android SDK Build Tools **36.0.0**, the tested version, with Android Studio's SDK Manager or `sdkmanager "build-tools;36.0.0"`. If doctor cannot find it, point `ANDROID_HOME` at the SDK directory containing `build-tools`. The patcher also checks `PATH`, `ANDROID_SDK_ROOT`, and common SDK locations. [Android SDK Manager](https://developer.android.com/tools/sdkmanager) · [Build Tools](https://developer.android.com/tools/releases/build-tools)
2. For signed output, install a JDK with working `java` and `keytool`. Set `JAVA_HOME` to its root or place its bin directory on `PATH`. JDK 17 runs the CI signing tests. The first signed patch creates a private local key. Future builds use it again. `--unsigned` still requires `zipalign`. [Temurin JDK](https://adoptium.net/temurin/releases/)
3. Run `python patch.py --doctor --game ID` again. The SDK checks exercise the 16 KiB alignment flag and the APK signer's alignment-preservation option. Device installation is separate and only requires Platform Tools if requested. [zipalign](https://developer.android.com/tools/zipalign) · [apksigner](https://developer.android.com/tools/apksigner)

For UndertaleModCli, GDRE or FFmpeg, follow the upstream URL and executable hint in doctor. Choose the archive for the host OS and CPU. Preserve companion files when extracting. Upstream GDRE 2.6.4 hashes used by CI are pinned per OS in `tools/ci_install_gdre.py`. On another release, compare its digest to the publisher's checksum. FFmpeg must include the libx264 encoder for video conversion. Doctor reports discovery and capability checks. Run `--check` on the selected input to exercise its actual adapter.

## Upgrade and storage

Unpack a new release alongside the old version. Recreate the virtual environment for the interpreter you use. Keep a backup of output APKs, saves and your signing state. On Windows the generated key lives under `%LOCALAPPDATA%\android-4x3-patches`. On macOS/Linux it lives under `${XDG_DATA_HOME:-~/.local/share}/android-4x3-patches`. Keep the key and accompanying password files private. Losing them can prevent updates to an app you previously signed.

Android rejects updates across signing keys. Back up saves before changing installations. Uninstalling the original to resolve a conflict can erase its app data. The GUI only writes an APK to disk. Report a problem with the game ID, build, host OS, Python version and sanitized error. Omit personal paths, APKs and key files. [Contributing](../CONTRIBUTING.md)
