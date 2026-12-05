# Android 4:3 Patches

Some Android games draw a widescreen frame even on a 4:3 handheld. Stretching that frame distorts the characters. Cropping it loses the edges. This local utility changes the game's own camera, viewport or layout settings in a user-supplied APK. Where the engine permits, the player sees more above and below while retaining the original horizontal view.

![Field Survey on the same 4:3 Android display before and after patching. The station and two markers stay in place while the planet and a supply box come into view.](docs/media/demo-comparison.png)

**Try it in under a minute.** Watch the [12-second demonstration](docs/media/demo-workflow.mp4) ([GIF](docs/media/demo-workflow.gif)) or open the included Field Survey APK in the desktop utility. This original, offline Android scene is freely redistributable. The two images above come from running the original and patched builds on the same Android emulator. [Demo source and reproduction](demo/README.md)

## Run it

Download and extract the portable ZIP, open a terminal in the folder, and run the following with **Python 3.11+ and Tk**. The demo compatibility check uses only Python's standard library. [Download the latest release](https://github.com/danielbuva/android-4x3-patches/releases/latest)

```sh
python gui.py demo/field-survey.apk
```

Use `python3` on Unix or `py -3` on Windows if that is how your Python is installed. Select your own APK with **Browse**. Signing a new APK needs Android SDK Build Tools and a JDK. The utility identifies the required tools for each game. [Desktop controls and file drops](docs/desktop.md) · [Per-game setup](docs/setup.md) · [Patching guide](PATCHING_GUIDE.md) · [Source distribution and verification](docs/releases.md)

<img src="docs/media/desktop.png" width="579" alt="Native macOS patch utility with Field Survey selected, camera and HUD targets recognized, and a separate output destination">

The window appeared in **242 ms** on the measured M2 Pro. Idle RSS was **104.8 MiB**, including the Python interpreter and Tk. [Method, empty-window baseline and build measurements](docs/benchmarks.md)

### Useful commands

```sh
python patch.py --check --json demo/field-survey.apk
python patch.py --doctor --game demo-field-survey
python patch.py --output output/field-survey-4x3.apk demo/field-survey.apk
python patch.py --list-games --json
```

## Compatibility and evidence

A package name selects a candidate patch. Each adapter checks the relevant resource identity, instruction context or audited binary revision. Missing and ambiguous required targets stop the build. The pipeline aligns and signs a separate APK, checks its contents and re-runs the adapter on the finished file.

**Start with the [compatibility registry](docs/compatibility.md)** for per-build evidence, limitations, experimental patches and games that already support 4:3. The registry separates device observations from structural checks and clean-to-signed reproduction. Historical gameplay observations apply to the reported build and scenes. The maintainer has confirmed a fix for the Hollow Knight rooms reported as off-screen. [Verification record](VERIFICATION.md) · [Hollow Knight field report](https://github.com/danielbuva/android-4x3-patches/issues/3)

**Mina the Hollower** uses an opt-in patch for the unofficial ARM64 Android port `1.0.0a` (version code `2`). [Mina quick start](games/mina-the-hollower/README.md)

Recognized inputs can also receive intentional, silent changes to source branding, startup, advertising, analytics or controls. The applicable changes depend on the adapter and input. [Patch behavior by game](docs/patch-behavior.md)

Commercial games require your own lawfully obtained standalone or merged APK. The workflow operates locally. The output uses your local signing identity. Android generally rejects it as an update to a publisher-signed installation. Back up saves before replacing an installed copy. An uninstall can erase private app data.

## Engineering

- [Case study and architecture](docs/case-study.md) explains the ARM64 guards, engine-specific changes, and what output verification can establish.
- [Benchmarks](docs/benchmarks.md) measure GUI startup, memory, signing and temporary disk use on small and large synthetic inputs.
- [Input and signing safeguards](docs/security.md) and the [dependency and secret audit](docs/audit.md) describe the trust boundary and its limits.
- [Contributing](CONTRIBUTING.md) walks through the example adapter, failure tests and physical acceptance.
- [Portfolio notes](docs/portfolio.md) collect a short walkthrough, reusable descriptions and interview questions.

### Optional adopted SD storage

The CLI can install the signed APK to an already adopted SD card with `--install-adopted`. This opt-in operation requires ADB and a device whose primary shared storage already uses that card. [Device and save-data instructions](PATCHING_GUIDE.md#installation)

Patch code and the original demo are provided under the [MIT license](LICENSE). This independent project has no affiliation with game publishers. [Third-party notices](THIRD_PARTY_NOTICES.md)
