# Mina the Hollower (unofficial Android port)

This experimental adapter targets version `1.0.0a`, version code `2`, package `com.teampacheworks.minathehollower`, on ARM64. Supply your own APK. The source used for reproduction had SHA-256 `cd0bfdff8faf272d032e1b17e6ad1858a389435779cf3b33274a32970bad0746`. The patcher verifies the embedded engine and Android renderer against exact SHA-256 digests and checks the original ARM64 instruction at each edit site. A different binary or a mixture of original and patched targets is rejected.

Run these commands from the repository directory on macOS or Windows. [Python and Android Build Tools setup](../../docs/setup.md)

```text
python patch.py --allow-experimental --check "Mina input.apk"
python patch.py --allow-experimental "Mina input.apk" -o "Mina-the-Hollower-v1.0.0a-4x3.apk"
```

Select **Fit** in the Android launcher. Use a fresh installation for this build. The port loads an extracted copy of its engine, which can persist across an in-place update. Removing the old installation can erase saves. [Signing and installation](../../docs/setup.md)

The adapter keeps the engine’s 256-pixel width and extends the render target from 144 to 192 lines. The presentation bridge fits that framebuffer proportionally into the Android surface. At 1280×960, each logical pixel occupies a 5×5 block. The tile renderer and darkness grid cover the taller viewport with their existing margins. Room triggers retain their original camera bounds. The map header and checklist use the taller frame’s upper edge.

The title actions and copyright move as a group. The flame and animated frame use the same position for the selected title action. The gameplay HUD and pause panels travel together from the lower edge when pausing and reverse together when resuming. The pause header settles beneath the HUD, with inventory in the center. The footer frame, descriptions, and action prompts share a lower anchor that leaves room for the full frame. Room-name text and both frame placements move up by the same amount. The weapon chest keeps its description, frame, and icon together at the lower edge. Scripted and ordinary dialogue share an edge adjustment that retains each scene’s choice of upper or lower placement. The boss introduction label moves toward the lower health bar, and the intro boat moves independently of its background.

The Modifiers screen uses the taller menu for its list and scrollbar and anchors the description panel at the bottom. The Manual uses the taller scrolling area and places its control prompts and their footer at the lower edge.

Automated checks cover native target recognition, rejection of mismatched instructions, nested ZIP rebuilding with unrelated assets retained, and recognition of an already-patched package. A signed reproduction from the source above was built and verified on macOS. The expanded opening scene was observed on a 1280×960 Android handheld. Later rooms, boss encounters, localized dialogue and touchscreen controls require additional device checks.
