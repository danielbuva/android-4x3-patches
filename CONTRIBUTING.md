# Adding a display patch

Start with Field Survey. Its Android source, redistributable APK and patch fit in this repository. From the project root:

```sh
python patch.py --check --json demo/field-survey.apk
python patch.py --output output/contributor-demo.apk demo/field-survey.apk
python patch.py --check --json output/contributor-demo.apk
```

The first report recognizes an original camera window and lower HUD anchor. The second records the rebuilt and signed output. The last reads that file independently and should report both targets as patched. The SDK and JDK are needed for the middle step. [Setup](docs/setup.md) · [Runnable demo](demo/README.md) · [Adapter](games/demo-field-survey/patch_impl.py) · [Regression tests](tests/test_field_survey.py)

## Adapter contract

1. Add a directory under `games/`. Its `config.json` states the package IDs, engine, required entries, build references, dependency IDs, evidence and limitations. Keep observations about already-native or deferred games in `games/observations.json`. Start from the [demo config](games/demo-field-survey/config.json).
2. Export `REQUIRED_ENTRIES`, `probe(extracted)` and `apply(extracted, output_dir)` in `patch_impl.py`. The registry checks that required entries agree. The core supplies a mapping of APK entry names to private local files. It loads the selected adapter on demand.
3. Make the probe read-only. Return an explicit `state` and named targets. Recognize original and patched forms. A missing required target is unsupported. Multiple equally plausible required sites are ambiguous. Define any accepted partial state precisely and test its path to the complete state.
4. In `apply`, recheck assumptions before writing. Place replacements under the supplied work directory and return an entry-name to path mapping. The shared engine owns archive assembly, signing, verification and publication.
5. Use the narrowest identity the evidence supports. Check Unity hierarchy, object type and component identity together. Check ABI, executable mapping, instruction alignment and surrounding semantics for a native edit. If offsets are build-specific, require an audited target-entry fingerprint. A filename or a version string alone cannot identify an instruction.
6. Use self-authored test data covering a unique match, a changed required field, duplicate matches, a previous output and a failed build. Keep the source immutable. Use a real Android tool round trip when the change affects packaging, signing or compiled scripts.

## Evidence and review

Describe the change in terms of player-visible behavior. List the build, adapter expectations and what was physically exercised. Keep the camera position and aspect conditions constant in A/B captures. Check left and right landmarks, proportional geometry, extra vertical coverage, HUD anchors and hit areas. Check scene transitions, finite backdrops and text in menus. Report failures beside successes. A new claim of physical support needs device evidence for the relevant patch revision.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -ra
python tools/compatibility_report.py
git diff --check
```

Check the test summary for skipped native tools. CI configuration and the verification record describe which jobs use real Android Build Tools and GDRE. [Verification](VERIFICATION.md) · [CI](.github/workflows/platforms.yml)

Submit original transformation code, minimal independently created fixtures and redacted reports. Omit proprietary source, game APKs, artwork, extracted binaries, keys, device serials and absolute paths. Keep modifications scoped to presentation and document any existing companion with different behavior. PRs involving licensing, purchases, authentication or distribution of game copies fall outside the project.

Use the issue tracker to report off-screen content or a failed target. Include the exact scene, package/build, host tools, screen dimensions and reproducible steps. Screenshots are optional when you have permission to publish them. [Issue tracker](https://github.com/danielbuva/android-4x3-patches/issues)
