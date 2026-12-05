# Changelog

## 1.2.0

- Added an opt-in 4:3 patch for the unofficial ARM64 Android port of Mina the Hollower `1.0.0a` (version code `2`). It extends the viewport and adapts the title effects, HUD, pause screen, dialogue, and transitions. [Requirements and supported build](games/mina-the-hollower/README.md)
- The adapter checks the embedded native binaries and verifies the rebuilt APK. The release includes the portable patcher. Supply your own APK.

## 1.1.0

- Added a compact Tk interface and per-game dependency diagnostics.
- Windows launchers now resolve relative APK and output paths from the calling directory, matching the POSIX launcher. Workflows starting elsewhere can use absolute paths to keep a fixed destination.
- Added the original Field Survey Android example, a signed integration test and a before/after demonstration.
- Recorded per-game verification evidence and known limitations alongside target definitions.
- Documented the existing conditional transformations, including branding, advertising and analytics changes. [Patch behavior](docs/patch-behavior.md)
- Strengthened archive validation, output publication and signing-key creation.
- Added a Linux CI target, hash verification for the GDRE test tool, and reproducible portable source packaging.

The initial GitHub distribution is a prerelease. Automated checks and the signed Android emulator demo cover the release workflow. The revised candidate awaits a fresh physical handheld pass with commercial games.

Existing CLI patch commands and local signing keys continue to work. Check the current verification record before applying a patch to another build. [Verification](VERIFICATION.md)
