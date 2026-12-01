# Audit and public repository snapshot

## Dependency audit

On December 1, 2026, pip-audit 2.10.1 queried the PyPI advisory service for the Python 3.11 macOS arm64 resolution of the runtime and development requirements. At the baseline commit, the scanner emitted 44 rows across Pillow 12.3.0 and pytest 8.4.2, including a duplicate pytest advisory. Updating the two pins to 13.0.0 and 9.2.0 respectively left **zero known advisory matches across 21 resolved distributions**. A second scan covered all 22 exact CI pins, including the Windows-only Colorama dependency, and returned zero matches. The optional tkinterdnd2 0.7.0 wheel also returned zero matches. Dependency metadata and advisory results can change between runs. [pip-audit](https://github.com/pypa/pip-audit)

Run from the repository root, with a disposable path for the resolved manifest. The resolver includes indirect dependencies before the scanner runs.

```sh
uv pip compile --python 3.11 --no-header --no-annotate -o resolved-audit.txt requirements-dev.txt
uvx --from pip-audit==2.10.1 pip-audit --strict --no-deps --disable-pip -r resolved-audit.txt
uvx --from pip-audit==2.10.1 pip-audit --strict --no-deps --disable-pip -r requirements-drop.txt
# Check every pinned distribution, including platform-specific CI dependencies.
python -c "from pathlib import Path; print(chr(10).join(line.split()[0] for line in Path('.github/ci-lock.txt').read_text().splitlines() if line and not line[0].isspace()))" > resolved-ci-audit.txt
uvx --from pip-audit==2.10.1 pip-audit --strict --no-deps --disable-pip -r resolved-ci-audit.txt
```

Each result concerns known PyPI advisories for those versions. Java, Android SDK Build Tools, the Tcl/Tk runtime, native binaries inside wheels, and external game-engine utilities require their own upstream security updates. An audit of package metadata cannot establish the safety of a supplied APK.

## Secret scan

Gitleaks 8.30.1 scanned all 49 reachable local and fetched commits through `d03276e`, then the extracted release archive containing 215 files. Both runs returned zero findings with the default rules and full value redaction. Run the following on a clean checkout to cover reachable Git history and delivery files. Keep local APKs, keystores and development environments outside the scanned source tree. [Gitleaks](https://github.com/gitleaks/gitleaks)

```sh
gitleaks git --redact=100 --log-opts=--all .
gitleaks dir --redact=100 .
```

## Public signals

The public repository API returned **17 stars** and **2 forks** on December 1, 2026. The releases endpoint returned an empty array, so no GitHub release asset download total was available. Installed copies, active users and devices are unknown. The tool has no usage telemetry. [Repository metadata](https://api.github.com/repos/danielbuva/android-4x3-patches) · [Release metadata](https://api.github.com/repos/danielbuva/android-4x3-patches/releases)

The upstream November 27 workflow at `3e167a6` passed on GitHub's macOS and Windows runners. Use the workflow for the particular commit under evaluation when reporting platform verification. [Upstream job results](https://github.com/danielbuva/android-4x3-patches/actions/runs/45929379881)
