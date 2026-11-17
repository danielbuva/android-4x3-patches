# Hyper Light Drifter — deferred 4:3 conversion

No verified 4:3 patch or startup-speed fix is available for this build.
The game is deliberately not registered with the patcher. `--allow-experimental`
does not enable it, and the normal Windows and macOS entry points reject its
package without producing an APK.

## Investigated input

| Field | Value |
|---|---|
| Package | `com.abylight.HyperLightDrifter` |
| Version | `1.1.99` (version code `1001099`) |
| Engine | GameMaker, native compiled game logic |
| Architectures | `arm64-v8a`, `armeabi-v7a` |
| APK size | 504,152,488 bytes |
| APK SHA-256 | `5455e20aa63fd72734b0037649d0ed52c503845de25fdaf511fc9296463307a9` |
| ARM64 `libyoyo.so` SHA-256 | `f3b0b6cbc4e95f5a20292235e9460c4c7c9b8517e9f532c2185222472d5deb27` |
| ARMv7 `libyoyo.so` SHA-256 | `1511ac0ac8e82178f64115fe13476d9b70d330f28ce9683b4ca7d36e88266fb4` |
| `assets/assets/game.droid` SHA-256 | `c1b85e0c3e0d618b295048ab22b9d06482b6581ff8dd259cdffc732e8cd9fdc0` |

These fingerprints identify the investigated input, not a supported patch target.
Other revisions have not been assessed. No game files are distributed here.

## Specific unresolved rendering contract

The archive has room, sprite, texture, audio and script-name metadata, but no
`CODE` bytecode chunk. Game logic resides in native `libyoyo.so`; the repository's
editable GameMaker-bytecode transformations cannot implement this conversion.
The ARM64 library retains names useful for continuing the investigation:

- `SCREEN.Create` initializes separate world-view, GUI, application-surface and
  back-buffer variables, including `WView_0`, `HView_0`, `guiW`, `guiH`,
  `guiRatio`, `appW`, `appH` and `viewRatio`.
- `HLD_view_set` reads camera width, height and position and maintains separate
  view bounds and deactivation bounds. Enlarging the camera requires checking
  visibility and activation behavior as well as the final image.
- `ScreenSurfDraw` uses GUI dimensions, application scaling and multiple overlay
  surfaces. `RefreshScreenSurface` has multiple surface-stretching calls;
  changing the final destination rectangle alone does not reveal extra world
  content and could distort the composed image.
- `WindowToWorldX/Y` and `WorldToWindowX/Y` are separate native functions.
  Touch mapping must be verified against the new presentation.

A guarded transformation coordinating these paths has not been established.
No native camera patch was applied, and no expanded gameplay result was tested.
This is an unresolved implementation and verification blocker, **not proof that
all future native-code approaches are impossible**. A letterboxed, stretched or
cropped output is not accepted as a 4:3 conversion.

Revisit with matched original/expanded scenes showing preserved horizontal
coverage and added vertical content, proportional rendering, correct edge HUD
and menus, and matching touch coordinates at 1280×960. Fixed-aspect videos must
retain their full image with borders when necessary. Both native architectures
need guarded targets, or unsupported architectures must be explicitly rejected.

## Startup investigation and checks

The source already sets `SplashscreenTime=0` in its packaged options. Its large
game archive, native libraries and intro/finale videos are stored uncompressed
in the APK. There is no demonstrated startup fix from merely changing ZIP
compression or that splash option.

On macOS, an original-aspect companion was rebuilt, aligned and signature-checked.
Entry comparison confirmed unchanged game libraries, game archive and artwork.
A bounded ARM64 device launch reached the legitimate publisher screen, autosave
notice and first-run name-entry screen without a fatal crash in the captured
process log. Package, private data and primary shared storage placement were
verified on adopted storage; the temporary installation was subsequently removed.
This was a startup check, not a gameplay, audio, touch or performance acceptance
test. No before/after startup benchmark was performed, so no speed improvement
is claimed.

The macOS CLI was checked to reject this unregistered package. Windows execution
with this source APK was not tested. There is no game-specific release or reusable
4:3 transformation to download; this note records the deferral and resumption
requirements only.
