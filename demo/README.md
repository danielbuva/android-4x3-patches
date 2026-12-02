# Field Survey

Field Survey is an original, offline Android scene made for this repository. The input APK, Java activity, scene geometry and layout profile are redistributable under the [project MIT license](../LICENSE). The fixture includes no game files or external artwork.

![The same survey station before and after patching, with the planet, supply crate and lower HUD visible in the taller frame.](../docs/media/demo-comparison.png)

Watch the silent walkthrough as an [inline animation](../docs/media/demo-workflow.gif) or [download the MP4](../docs/media/demo-workflow.mp4). These are screenshots of the running Android app on the same API 35 AOSP ARM64 emulator (37.3.10), with WebView 124.0.6367.219 at 1280 × 960. The central 1280 × 480 pixels match exactly. Both views use the same scene, camera center and horizontal scale. The station stays put. The 4:3 patch adds 60 world units above and below, and moves the instrument strip to the new lower edge.

## Try it

Select [field-survey.apk](field-survey.apk) in the desktop utility or run these commands from the repository root. The first command only needs Python. Building the signed output also requires a JDK and Android SDK Build Tools 36.

```sh
python patch.py --check demo/field-survey.apk
python patch.py demo/field-survey.apk -o output/field-survey-4x3.apk
python patch.py --check --json output/field-survey-4x3.apk
```

The first check reports `original` for both targets. The final check reports `patched` for both. The fixture is intentionally unsigned so anyone can rebuild and compare it exactly. The utility signs its output locally. Android requires matching signing identities for in-place updates. The demo never installs an app or touches a device automatically.

For a desktop preview, open [the original scene](assets/scene.html) from a local checkout and resize the browser to 4:3. To view the actual output, copy only `assets/scene.html` and `assets/viewport.css` from **your own signed Field Survey APK** into one folder and open that HTML file. The bundled Android activity displays these same files in the system WebView with network requests blocked.

## Reproduce the fixture

The app has a single activity, uses Android’s system WebView, requests no permissions, and targets API 35 with minimum API 26. To rebuild, install a JDK, Android SDK Platform 36 and Build Tools 36.0.0. Set `ANDROID_HOME` to the SDK if the builder does not discover it. Choose a new output filename for each build. The builder calls the SDK tools directly and needs neither Gradle nor a network connection.

```sh
python demo/build.py --output output/field-survey.apk
python -c "from pathlib import Path; assert Path('output/field-survey.apk').read_bytes() == Path('demo/field-survey.apk').read_bytes()"
```

[build.py](build.py) compiles [the manifest](AndroidManifest.xml) with AAPT2, compiles [the Java source](src/SurveyActivity.java) with debug metadata disabled, converts it to DEX with D8 and writes a sorted ZIP with fixed metadata. The included unsigned fixture has SHA-256 `de7db21205358e0a945be831fe68715127452c2a99d91b6417e0562e18c4b8ac`. OpenJDK 21 and 26 on macOS ARM64 and OpenJDK 17.0.21.1 on Ubuntu 24.04.4 x86-64 all reproduced these bytes with Android SDK Build Tools 36.0.0 and Platform 36. Local signing keys and certificates are deliberately outside that comparison.

## Verify rejection and signing

```sh
python -m pytest -q tests/test_field_survey.py
```

The integration test uses the public CLI, a temporary local signing identity, real zipalign and independent apksigner v2 verification. It compares unchanged archive payloads, checks the original input, and reopens the rebuilt camera and HUD. Four altered profiles exercise duplicate, missing, unknown and mismatched settings. A fresh-build test independently compiles the source and compares the entire APK byte-for-byte. Local runs skip unavailable SDK operations. The native CI job requires both signing and source reproduction.

The [example adapter](../games/demo-field-survey/README.md) documents the target grammar and authoring contract. The demo demonstrates a fixed orthographic camera window and HUD anchor. Commercial adapters have separate evidence for their native code, game logic, UI and gameplay behavior.

## Inspect the captured pixels

Download the original Android screenshots at full resolution. Both are 1280×960. The center strip from y=240 through y=719 is identical across all RGB channels. The different sky, foreground and HUD are visible outside that strip. [Original APK frame](../docs/media/demo-android-before.png) · [Patched APK frame](../docs/media/demo-android-after.png)

To repeat the comparison using Pillow from the repository root:

```python
from PIL import Image, ImageChops

before = Image.open("docs/media/demo-android-before.png").convert("RGB")
after = Image.open("docs/media/demo-android-after.png").convert("RGB")
assert before.size == after.size == (1280, 960)
center = (0, 240, 1280, 720)
assert ImageChops.difference(before.crop(center), after.crop(center)).getbbox() is None
```

## Reproduce the Android comparison

Use a fresh disposable AOSP emulator configured for a 960 × 1280 display at 160 dpi. The app requests landscape. The example below uses a POSIX shell and addresses one explicitly selected emulator. Set `FIELD_SURVEY_EMULATOR` to its serial from `adb devices`. Run the following commands only after the property check prints `1` and the package check produces no path.

```sh
adb -s "${FIELD_SURVEY_EMULATOR:?select a disposable emulator}" shell getprop ro.kernel.qemu
adb -s "$FIELD_SURVEY_EMULATOR" shell pm path org.android4x3.fieldsurvey
```

Build the signed 4:3 output as above. Sign the original input with the same patcher-managed key. The example assumes the output directory exists.

```sh
python -c "import sys; sys.path.insert(0, 'src'); from pathlib import Path as P; from android4x3.signing import align_apk, sign_apk; align_apk(P('demo/field-survey.apk'), P('output/original-aligned.apk')); sign_apk(P('output/original-aligned.apk'), P('output/original.apk'))"
adb -s "$FIELD_SURVEY_EMULATOR" install output/original.apk
adb -s "$FIELD_SURVEY_EMULATOR" shell am start -W -n org.android4x3.fieldsurvey/.SurveyActivity
```

Wait for the outpost to appear. Dismiss any first-use fullscreen prompt on the emulator. Capture the original, update it with the same-key signed output, wait for the scene to appear again and capture the result.

```sh
adb -s "$FIELD_SURVEY_EMULATOR" exec-out screencap -p > output/before.png
adb -s "$FIELD_SURVEY_EMULATOR" install -r output/field-survey-4x3.apk
adb -s "$FIELD_SURVEY_EMULATOR" shell am start -W -n org.android4x3.fieldsurvey/.SurveyActivity
# After the planet and supply crate appear
adb -s "$FIELD_SURVEY_EMULATOR" exec-out screencap -p > output/after.png
python demo/record.py --android-captures output
```

[record.py](record.py) also accepts `--chromium /path/to/chrome-headless-shell` to reproduce the comparison on a desktop without an emulator. It verifies a genuine CLI patch and safe rejection, then uses the original and rebuilt APK assets for the desktop render. Both modes check identical dimensions and unchanged central world pixels. Pillow 10.1+ is used only to prepare the media.

The 12-second walkthrough combines a continuous capture of the real macOS utility with the Android emulator screenshots. The capture harness delivered file-drop events to the native TkDND handlers and a button press and release to Apply. The window shows the actual signer and final verification states. FFmpeg slowed the footage to two-thirds speed for readability. To assemble a new recording, capture the utility window while performing the same sequence and pass the observed second offsets of Apply, verified output and rejection.

```sh
python demo/record.py --android-captures output --gui-recording output/gui.mp4 --events 2.63 3.41 5.75
```
