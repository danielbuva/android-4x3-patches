# Changing what the game renders on a 4:3 screen

A centered 1280×720 frame fits on a 1280×960 display with 120 unused rows above and below. Stretch it vertically and a circle becomes an ellipse. Enlarge it uniformly to fill the display and objects disappear at the sides. A game engine can instead draw a taller view at the original scale. That changes more than the framebuffer. The camera may use its dimensions for level boundaries, while menus, touch layers and culling planes each use different coordinate systems.

The original Field Survey application makes the geometry visible. Both builds draw the same station, character and two beacons at the same coordinates. The patch opens the scene's vertical window and moves its lower instrument strip. The planet and supply box appear in the newly visible area. The central 1280×480 strip is pixel-identical in the two Android emulator captures. This is a controlled, two-target example. The production adapters below illustrate the additional constraints in commercial engines. [Before and after](media/demo-comparison.png) · [Demo and measurement procedure](../demo/README.md)

## One pipeline, two entry points

```mermaid
flowchart TD
    gui["Tk desktop window"] --> core["Python orchestrator"]
    cli["Command line"] --> core
    core --> read["Validate ZIP and read Android manifest"]
    registry["Bundled game definitions"] --> choose["Choose adapter by package"]
    read --> choose
    choose --> probe["Probe required targets on private copies"]
    probe -->|Original| edit["Apply guarded transformations"]
    probe -->|Already patched| rebuild["Rebuild archive"]
    probe -->|Unknown or ambiguous| stop["Return diagnostic"]
    edit --> rebuild
    rebuild --> align["Align with Android Build Tools"]
    align --> sign["Sign with local key"]
    sign --> verify["Check signature, alignment, contents, manifest and targets"]
    verify --> publish["Publish separate APK"]
```

The diagram follows the normal signed build. Check-only stops after detection. An already-patched input can still be rebuilt and signed from the CLI. Experimental adapters require explicit acknowledgement before their probe runs. The GUI submits the same arguments, receives structured reports and schedules window updates on the Tk event loop. A slow converter runs outside that loop. [Orchestration](../src/android4x3/cli.py) · [Registry loader](../src/android4x3/registry.py) · [Desktop utility](../src/android4x3/gui.py)

## Package identity narrows the search

The patcher reads package and build metadata from Android binary XML. A package ID selects an adapter. A version string explains which input the user supplied. Neither proves the correct camera or resource is present. The archive's signing block, compression and unrelated entries can change without changing the target program. Rejecting every unfamiliar whole-APK hash would exclude those copies and still give a poor account of what the patch writes.

The module declares the archive entries it needs. Some adapters try known bundle names first, validate the objects inside them, and fall back to a broader configured search if required objects are missing. Each matcher defines the identity and cardinality it can defend. For example, Skul checks serialized camera and canvas fields and rejects two plausible matches. Other modules deliberately require a fingerprint of the individual target. Even within one package, the Hollow Knight Mono and IL2CPP ports require different transformations. [Manifest reader](../src/android4x3/manifest.py) · [Matcher fixtures](../tests/test_matchers.py) · [Hollow Knight ports](../games/hollow-knight/README.md)

## Two ways to identify native instructions

**Afterimage** changes two instructions in an audited ARM64 Unreal library. For each site the adapter resolves its virtual address against an executable file-backed ELF mapping, verifies its surrounding bytes are unique, and checks the instruction's original or patched form. It normalizes those sites back to their original bytes before hashing the library. This accepts the known states while rejecting an unrelated native modification anywhere else in that library. A separate semantic edit locates the game's Android theme and adjusts a focus border. Replacing the entire resource table from a development copy would overwrite unrelated content. [Adapter, including `native_state` and `focus_theme`](../games/afterimage/patch_impl.py) · [Tests](../tests/test_afterimage.py)

**Silksong** uses instruction shapes and register relationships. Branch targets and constant-page addresses can move across builds. The matcher checks the surrounding sequence within executable ARM64 load segments, then requires a unique original or patched result. A matching byte sequence in a data segment cannot qualify. This admits some layout changes that an exact native fingerprint would reject. It still declines ambiguous builds and cannot establish that every downstream use of the camera changed appropriately. [Adapter](../games/silksong/patch_impl.py) · [AArch64 coverage](../tests/test_matchers.py)

## Engine-specific invariants

| Implementation | What makes a change viable | What else has to agree |
|---|---|---|
| Godot, Mega Man X Regenesis | A binary project setting controls the logical height, and compiled GDScript controls tracking. | The patch keeps the original reference height in camera calculations, recompiles scripts and updates sizes and content digests in the sparse PCK index. A script file that looks correct on disk can still disagree with the engine's index. |
| GameMaker, Advent Neon | Bundled structural scripts check the resources in a user-supplied archive through UndertaleModCli. | Camera views, room composition, the GUI and draw surfaces have independent sizes. Positive original and patched probes together are ambiguous. |
| Unity, Hollow Knight | Runtime selection distinguishes managed Mono methods from an IL2CPP library. | The port can restore inventory transforms while opening the menu. An asset-only edit misses that runtime behavior. A cached extracted bundle can also make an updated installation display earlier assets. |

[Godot adapter and sparse index](../games/mega-man-x-regenesis/patch_impl.py) · [GameMaker probe](../src/android4x3/gamemaker.py) · [Mono device observations](../games/hollow-knight/README.md)

## What a rendering experiment can settle

The historical Cuphead investigation measured the same running scene in two projection modes. The recorded horizontal span remained 1578.298462 world units. The vertical span rose from 887.792847 to 1183.723877, while zoom and stored orthographic size stayed constant. Earlier attempts that changed the stored size also changed values used by camera bounds. Applying the projection after the original viewport calculation separated the rendered view from that state. The expanded view also revealed the limits of authored background art. Cuphead remains a separate experiment outside the normal patch catalog. [Measurements, limitations and investigation record](../games/cuphead/README.md)

## What makes an output publishable

The reader validates archive structure and reads the input payloads before patching. The selected adapter writes to a private workspace. The rebuild removes stale signing records and incorporates its declared replacements and any recognized secondary transformations. The final file is aligned before signing. Android's tools check the signature and alignment. The patcher compares the expected member contents and compression methods, package and version, then reopens the relevant entries and runs the game probe again. A target that reads as original at that point aborts publication. A concurrent builder that picked the same destination cannot silently replace the winner under the default settings. [Archive processing](../src/android4x3/apk.py) · [Publication](../src/android4x3/output.py) · [Android alignment](https://developer.android.com/tools/zipalign) · [APK signing](https://developer.android.com/tools/apksigner)

This accounts for the bytes. Visible seams, wrong scene transitions, unreadable menus, missed touch hit areas and game-specific network behavior need runtime evidence. Historical device checks state what was played. The synthetic demo provides a redistributable input on which anyone can exercise the complete pipeline. [Compatibility evidence](compatibility.md) · [Verification record](../VERIFICATION.md) · [Secondary patch behavior](patch-behavior.md)

## Costs worth measuring

The Tk front end avoids packaging a browser or server. Its process still pays the interpreter and native toolkit startup cost. On the measured M2 Pro, idle RSS and time to a mapped window are reported alongside an empty-Tk control. During a signed 128 MiB synthetic run, the Java/SDK processes dominated peak memory. Releasing the unsigned intermediate after alignment reduced peak temporary data by about one APK on that workload. Results include the source size, sampled process-tree memory, cache conditions and raw measurements. [Benchmark results](benchmarks.md)

## Remaining acceptance

- Reproduce unfamiliar commercial builds from lawfully obtained inputs and record the exact patch revision. Recheck the problem scenes, HUD, touch, transitions and finite artwork on physical 4:3 hardware.
- The maintainer confirmed the previously reported Hollow Knight off-screen rooms were fixed. The original report omitted the port/build. A matched release ID or an authorized same-scene capture would improve the public evidence trail.
- Distinguish original commercial-device evidence from this change set's synthetic emulator, desktop and packaging tests. Publisher-approved real-game imagery and personal contribution attribution require the owner's confirmation.
