# Android 4:3 Patches — portfolio notes

## Short description

A local desktop and command-line utility that adapts Android games for 4:3 handhelds. Engine-specific adapters recognize supported camera and UI targets, rebuild and sign a separate APK, and verify its contents. An original Android scene lets reviewers run the complete workflow without owning a commercial game. [Watch the demonstration](media/demo-workflow.mp4) · [Engineering case study](case-study.md)

## Images and evidence

- [Actual desktop utility](media/desktop.png). The macOS window shows a recognized APK and both display targets.
- [Matched Android frames](media/demo-comparison.png). Both signed builds run on the same 1280×960 AOSP emulator. The original scene and screenshots are redistributable.
- [Device record](../VERIFICATION.md) and [generated catalog](compatibility.md). Refer to named builds, scenes and known limitations when describing commercial results.
- [Benchmark data](benchmarks.json) and [method](benchmarks.md). Quote the workload, sample and host with any number.
- [Public adoption snapshot](audit.md). GitHub reported 17 stars and two forks on December 1, 2026. Release downloads and active-user counts were unavailable.

## Candidate résumé bullets

Use a first-person ownership claim only for work you personally designed, implemented or tested. Replace “developed” or “implemented” with a narrower verb if your role was integration, investigation or maintenance.

- Developed an Android display-compatibility utility that identifies packages from binary manifests, validates engine-specific camera and layout targets, and verifies signed APK contents before publication.
- Implemented a shared Python CLI and desktop workflow with a reproducible Android fixture. On the same 1280×960 emulator, the patched scene retains the original horizontal framing, expands its logical height from 360 to 480, and moves its HUD.
- Implemented early cleanup of a completed APK build intermediate. On a 128 MiB synthetic workload the default path used 33% less sampled temporary storage than the same engine with retained work files, while performing the same final checks.

The architecture and measurements substantiate the technical claims. Confirm personal attribution, hardware ownership and any commercial screenshots before using them in a public profile.

## A 90-second interview walkthrough

**First 20 seconds.** Show the comparison. Point to the two beacons at the same horizontal positions and the fixed scale of the station. The extra sky and foreground explain the problem better than a claim about aspect ratio.

**Next 25 seconds.** Play the desktop recording or run the demo. Point out that identification selects an adapter and that two independent targets must agree. Show the deliberately incompatible input being rejected.

**Next 30 seconds.** Open Afterimage's `native_state`. Explain the executable mapping, original/patched instruction matches and normalized entry hash. Then contrast this with the Godot sparse-index check. A correct graphics change can still leave a broken engine package.

**Final 15 seconds.** Show the verification boundary. A valid signature, identical unrelated members and a patched probe establish properties of a file. The emulator images and historical physical-device observations establish properties of specific running scenes.

## Questions to be ready for

| Question | Points to explain |
|---|---|
| Why use a package ID if it can be copied? | It narrows the search. Required resource types, expected native instructions, mapping and matching cardinality decide whether to write. |
| When would you use an exact hash? | A known native build with fixed offsets may require a canonical target-library hash. Different APK signatures or unrelated members need not invalidate it. |
| Why patch the HUD separately? | A camera can render more world space while HUD anchoring, touch coordinates, visibility tests or launch screens still assume the old layout. |
| How does a second run behave? | Probes recognize patched states. The core skips applying an original-to-patched edit to a completed input and checks the rebuilt file again. Local signing identities and tool versions affect APK bytes. |
| What if a process stops or two jobs race? | The work directory and staged output are separate from the source. The default publication operation refuses an occupied destination. Explain the limits of cancellation and what a hard kill can leave on disk. |
| How lightweight is it in practice? | Separate the source archive size, GUI RSS, an empty Tk baseline, Python patch-process RSS and the larger Java/SDK process tree. The benchmark gives each figure and its methodology. |
| What did a failed experiment teach? | Cuphead's logical camera bounds and projection are coupled. A projection-only probe showed more scenery without changing reported logical size. Finite artwork still limited the result. |
| What other behavior can change? | Describe intentional source-specific cleanup and the adapter's own behavior, including input, startup or telemetry effects where applicable. Describe the existing signature-wrapper caveat precisely. |

[Source-linked case study](case-study.md) · [Patch behavior](patch-behavior.md) · [Scope and contribution process](../CONTRIBUTING.md)
