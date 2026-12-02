# Reading compatibility evidence

The [compatibility catalog](docs/compatibility.md) is generated from the same game definitions that drive the CLI and desktop utility. Each record includes tested builds, adapter dependencies, display changes and limitations. Records can carry several kinds of evidence. Experimental status is an independent opt-in requirement.

| Evidence | What the record establishes |
|---|---|
| Device-tested | A maintainer physically examined the listed scope on a 4:3 Android device. The note gives the available scene and build details. |
| Signed reproduction | A clean or documented starting APK went through application, rebuilding, signing and final target verification. |
| Structurally verified | Synthetic tests or development outputs show recognized original and patched states. Read the note to distinguish current tests, archival results and pending retests. |
| Target detected | A matching target was identified. Runtime and device acceptance are pending. |
| Experimental | The transformation has documented limitations and requires explicit consent. All target guards still apply. |
| Unsupported | There is no registered adapter for this title or the actual input failed a required guard. |
| Native 4:3 | A previously observed Android build rendered at 4:3 without a patch. |

The historical [verification record at revision 3e167a6](https://github.com/danielbuva/android-4x3-patches/blob/3e167a6fb6786c98032a072aeb88e523f4c66f0c/VERIFICATION.md) documents physical checks, signed reproductions, archived post-state recognition and their limitations. The maintainer’s [physical-testing update](https://github.com/danielbuva/android-4x3-patches/commit/c070357) superseded older per-game configuration notes that marked visual checks pending. The later [Hyper Light Drifter update](https://github.com/danielbuva/android-4x3-patches/commit/3e167a6) retained the physical observations and restored its experimental designation because some scenes remain incomplete. Platform and release-candidate acceptance still require their own checks.

The package-specific records describe associated existing behavior, including conditional edits to advertising, analytics, credits, watermarks, touch controls, controller options and startup timing. Optional recognized source changes can be applied silently. A patch report focuses on the required display targets. Consult the module notes to understand the complete recipe before applying it.

## What to test on hardware

Start with a lawfully obtained copy and a backed-up save. Record the package, version, ABI, tested surface dimensions and exact patcher revision. Keep the original APK, signer, saves and device details private. Exercise the same camera position before and after, inspect HUD and menu edges, check touch targets and test transitions, text, cinematics and later-room framing. Capture shareable media only when authorized. Note every observed limitation and exactly which scenes were checked.

The [historical Hollow Knight clipping report](https://github.com/danielbuva/android-4x3-patches/issues/3) described off-screen rooms. The maintainer confirms those issues were fixed. The report does not identify its port or the fixing revision. The separately recorded Mono 1.3.0.0 reproduction and opening-gameplay checks cover that specific build.
