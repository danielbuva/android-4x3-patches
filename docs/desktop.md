# Patch an APK on the desktop

Open a terminal in the extracted utility directory. Try the included Field Survey app first.

```sh
python gui.py demo/field-survey.apk
```

Use Python 3.11 or newer. On systems where the command is named `python3`, substitute that name. If the window fails to open, run `python -m tkinter` with the same interpreter. Python's desktop installer or your distribution's matching Tk package supplies this binding. [Installation and game-specific tools](setup.md)

1. Select **Browse** or press **Ctrl+O** (**⌘O** on macOS). The window reads the APK manifest, checks archive integrity and runs the selected game's target probe.
2. Read **Patch targets** for the recognition result on this file. **Game evidence** summarizes the best recorded evidence for the registered adapter. Open **Details** for tested builds, limitations, individual target results and applicable tool diagnostics. If a tool is missing, follow its setup instructions and select **Check again**.
3. The proposed output sits beside the input. Use **Save as** to choose another location or an unused filename. An already-patched input shows its current state.
4. Select **Apply patch**. The engine checks the input again, writes to private working files, signs with the local key and verifies the result before publication. **Open folder** takes you to the saved APK.

**Cancel** or **Escape** requests a stop at the next stage boundary. A running external tool can take time to finish. Closing the window during work also waits for cleanup. Once final publication starts, let the saved output appear.

Experimental adapters show **Review patch**. Read the registered limitations before granting consent for the selected APK. Choosing a new input clears that consent. **Details** also offers **Create an unsigned APK for external signing**. Selecting it rechecks the tools needed for alignment and proposes a filename ending in `-unsigned.apk`. Sign and verify that artifact with your own Android signing tools before installation. The default output uses the patcher's local key. [Documented transformations](patch-behavior.md)

Installation on Android is a separate action. A changed signing key can prevent upgrading an existing app, and uninstalling it can erase local saves.

## Optional drag and drop

The file picker is available with a standard Tk installation. For external file drops, install the pinned TkDND wheel in the same Python environment as the utility.

```sh
python -m pip install --require-hashes -r requirements-drop.txt
```

Restart the utility and look for **Drop an APK here or browse**. Drop one APK into the window. If a platform or Tcl/Tk combination cannot load the native extension, **Browse** stays available.

## Implementation and verification

The interface uses Tk's themed controls and the installed windowing system's appearance. A worker thread calls the CLI's `run` entry point. Stage callbacks report work and check for cancellation. Only the main Tk thread updates controls. No service or background worker runs while the window is idle. The CLI exposes advanced signing and automation flags. [Engine](../src/android4x3/cli.py) · [Desktop implementation](../src/android4x3/gui.py)

The desktop screenshot shows the real Tk/Aqua window on macOS with Field Survey selected. Worker tests compare GUI and CLI reports and exercise safe cancellation. Native control tests exercise tool diagnostics, output collisions and per-input experimental consent when a display is available. File drops were exercised on macOS arm64 with the pinned wheel, Tcl/Tk 9.0.4 and a filename containing spaces and Unicode characters. A separate Xvfb run exercised the signed GUI workflow under Ubuntu 24.04.4 amd64 with Python 3.12.3 and Tk 8.6.14. This used Docker Desktop on Apple Silicon. Physical display, keyboard and file-manager acceptance remains environment-specific. [Regression tests](../tests/test_gui.py) · [Measured startup, working memory and patch times](benchmarks.md)

## Toolkit choice

Tk supplies the native file picker, system fonts, themed controls and keyboard traversal through the Python standard library. That keeps one Python implementation and works with a source ZIP. A separate native application per OS would introduce multiple interfaces to maintain. Qt and wxPython would add a toolkit installation for everyone. Tk's main trade-off here is external file drops, which require the small optional extension above. The measured cost of this decision, including total idle memory and an empty-window control, is in the [benchmark report](benchmarks.md).
