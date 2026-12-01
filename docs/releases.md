# Portable source releases

The distribution is one unsigned, architecture-independent Python source ZIP with CLI and desktop launchers, game definitions, the synthetic example and documentation. Run it with an installed Python and the tools for the game you choose. Every platform downloads the same bytes. [Setup and upgrades](setup.md)

## Build from a checkout

```sh
python tools/verify_release.py --ref HEAD --out dist
```

The builder reads only committed Git blobs. A development ZIP includes the commit abbreviation in its name. The verifier builds twice, compares SHA-256 digests and runs the packaged registry, GUI help and real demo identification in an isolated interpreter with site packages disabled. The ZIP normalizes source ordering, modes and timestamps. Reproduce compressed bytes with the same Python and zlib versions. Record both with `python -c "import sys,zlib; print(sys.version,zlib.ZLIB_RUNTIME_VERSION)"`.

For a numbered release, set the semantic version in `src/android4x3/__init__.py`, finish the changelog, review the exact tested commit and tag that commit `vX.Y.Z`. Run `python tools/verify_release.py --release --ref vX.Y.Z --out dist`. The matching tag and internal version are required. A pushed version tag triggers the three-platform test matrix, then uploads a CI artifact containing the ZIP, `SHA256SUMS` and `provenance.json`. The maintainer can attach those files to a GitHub release after reviewing the test results. The workflow has read-only repository permissions.

## Verify a download

From the directory containing the archive and checksum file, run `shasum -a 256 -c SHA256SUMS` on macOS or `sha256sum -c SHA256SUMS` on Linux. On Windows use `Get-FileHash .\android-4x3-patches-<version>.zip -Algorithm SHA256` and compare it to `SHA256SUMS`. Compare the source commit in the provenance record with the published tag. A checksum from the same download channel detects damaged files. A rebuild from an independently trusted source commit provides a stronger check. The provenance JSON is an unsigned build record.

## Platform and signing evidence

The review build at `15aca72` produced the same 1,244,590-byte unsigned source ZIP on GitHub's macOS 15, Ubuntu 24.04 and Windows Server 2025 runners. Its SHA-256 was `54feef91fce6a08a74157608918cece68c0eac78e7383298b36f77989acfaefe`. All three ran the real Android signing, Godot conversion, Field Survey and native Tk tests. The hosted Mac skipped the optional video conversion on that run and Windows skipped two POSIX process-group tests. The updated matrix provisions FFmpeg on every host. Check the workflow on the exact release commit when evaluating a later build. [Three-platform reproduction](https://github.com/danielbuva/android-4x3-patches/actions/runs/46640519458) · [Current workflow](../.github/workflows/platforms.yml)

A future standalone macOS application would need a Developer ID signing identity and Apple's notarization workflow for its intended distribution. Windows executables can use Authenticode with a certificate trusted by Smart App Control. Both require publisher identities and a protected signing workflow. No native installer, publisher signature or notarization is provided by this source packaging. Android APK signing uses the user's local Android key. [Apple notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) · [Microsoft code signing](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/code-signing-for-smart-app-control)

## Refresh test dependencies

CI verifies PyPI artifact hashes for the locked direct and transitive test packages. After changing a direct pin, regenerate the test lock with `uv pip compile --python-version 3.11 --universal --no-header --no-annotate --generate-hashes -o .github/ci-lock.txt requirements-dev.txt` and review the diff. The audit job checks the resolved Linux packages and the optional file-drop wheel against current advisories. It also runs the pinned Gitleaks binary after verifying its upstream SHA-256.
