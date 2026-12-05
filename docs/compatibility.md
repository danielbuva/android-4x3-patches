# Compatibility catalog

Generated from the game definitions with `python tools/compatibility_report.py`. Use `python patch.py --list-games --json` for machine-readable adapter metadata.

25 registered game adapters, including 3 experimental. 25 carry historical device observations with the scope stated below. The practice application and unregistered titles are counted separately.

Package identity chooses an adapter. The target probe decides whether the supplied APK can be patched. Build numbers describe the recorded inputs. Scope and unresolved issues appear below.

| Game | Recorded build | Evidence |
|---|---|---|
| [Advent Neon](#game-advent-neon) | 1.0.0 (version code 1000000) | Device-tested |
| [Afterimage](#game-afterimage) | 1.0.4 (50), arm64-v8a | Device-tested |
| [AM2R](#game-am2r) | 1.5.2 (version code 1005012) | Device-tested |
| [Baba Is You](#game-baba-is-you) | 617.0 (617) | Experimental · Device-tested |
| [Blasphemous](#game-blasphemous) | 1.9.0 (38) | Device-tested |
| [Children of Morta](#game-children-of-morta) | 1.1.4 (version code 41, arm64-v8a) | Device-tested |
| [Death Road to Canada](#game-death-road-to-canada) | 1.8.2 (version code 57, arm64-v8a + armeabi-v7a) | Device-tested |
| [Dusklight](#game-dusklight) | 1.4.1 (10401000) | Device-tested |
| [FAITH: The Unholy Trinity](#game-faith) | 1.0.0 (1000000) | Device-tested |
| [Grimvalor](#game-grimvalor) | 1.2.13 (version code 76, arm64-v8a) | Device-tested |
| [Hollow Knight](#game-hollow-knight) | 1.5.78.11833 (IL2CPP port), 1.3.0.0 (Mono port) | Device-tested |
| [Hotline Miami](#game-hotline-miami) | 1.0.180 (1000180) | Device-tested |
| [Huntdown](#game-huntdown) | 0.1 (version code 200040, source build b200040, arm64-v8a) | Device-tested |
| [Hyper Light Drifter](#game-hyper-light-drifter) | 1.1.99 (1001099), arm64-v8a | Experimental · Device-tested |
| [Mega Man X Regenesis](#game-mega-man-x-regenesis) | 1.00.82 (Android manifest 1.0.0, code 1) | Device-tested |
| [Mina the Hollower (unofficial Android port)](#game-mina-the-hollower) | 1.0.0a (2), arm64-v8a | Experimental · Device-tested |
| [Rogue Legacy](#game-rogue-legacy) | 1.4.1-r2 (version code 1, arm64-v8a and armeabi-v7a) | Device-tested |
| [Sea of Stars](#game-sea-of-stars) | 3.0.60158 (version code 60158, arm64-v8a) | Device-tested |
| [Shin Chan: Shiro & Coal Town](#game-shin-chan) | 1.0.2 (version code 11, arm64-v8a) | Device-tested |
| [Hollow Knight: Silksong](#game-silksong) | 1.2.0 (version code 8) | Device-tested |
| [Skate 3 Mobile](#game-skate-3) | 2.1.0 (20100) | Device-tested |
| [Skul: The Hero Slayer](#game-skul) | 1.0.13 (66) | Device-tested |
| [STALKER: Call of Pripyat Mobile](#game-stalker-call-of-pripyat) | 0.3 (version code 1, arm64-v8a and armeabi-v7a) | Device-tested |
| [Streets of Rage 4](#game-streets-of-rage-4) | 1.4.5 (version code 91, arm64-v8a) | Device-tested |
| [Vampire Survivors](#game-vampire-survivors) | 1.15.115 (version code 64958511) | Device-tested |

<a id="game-advent-neon"></a>

### Advent Neon

Device-tested. The public workflow reproduced a signed output, installed it on adopted storage and cold-launched it. The maintainer later recorded physical 4:3 testing. Per-scene results beyond launch are not enumerated.

- Package identifiers: `com.CryoGX.adventneonunofficialandroidportbyplayer1444`
- Engine: GameMaker Studio 2 VM (Undertale bytecode 17)
- Recorded builds: 1.0.0 (version code 1000000)
- Adapter dependencies: pillow, undertalemodcli
- Centered 1280x960 views and ports with 120 extra world pixels above and below
- 4:3 camera, GUI, pause capture, shader compositor, and video reset paths
- Expanded splash, cutscene, dialogue, objective, boss-intro, transition, training, stage-stat, and stage-clear UI
- Always-visible mobile control artwork hidden while input handling is preserved
- Title-scene and controls-guide foregrounds centered in the 4:3 frame
- Flash-warning foreground centered independently from its tiled background
- Recognized GameMaker runner startup logos replaced by a plain black loading frame
- Shared optional APKVision branding cleanup
- Limitation: Previously unauthored vertical world/background space, particles, cinematics, or encounter framing may need follow-up adjustments.
- Limitation: The visual mobile-control overlay is intentionally hidden; this does not add new controller mappings.

[Module notes](../games/advent-neon/README.md)

<a id="game-afterimage"></a>

### Afterimage

Device-tested. A signed macOS reproduction and a 1280×960 opening-gameplay camera trial are recorded. Later screens, touch targets and translations await owner review.

- Package identifiers: `com.aurogon.Afterimage`
- Engine: Unreal Engine 4.27.2 / AArch64
- Recorded builds: 1.0.4 (50), arm64-v8a
- Adapter dependencies: Python standard library
- Full viewport and expanded vertical camera field of view
- Remove the Android focus rectangle around the game view
- Limitation: Full gameplay, translated UI and touch acceptance remain open.

[Module notes](../games/afterimage/README.md)

<a id="game-am2r"></a>

### AM2R

Device-tested. The later verification update records a physical 4:3 test on the audited build. ABI-subset and splash tests cover structural acceptance. A scene-by-scene device log was not published.

- Package identifiers: `com.lojical.AM2R`
- Engine: GameMaker Studio YYC
- Recorded builds: 1.5.2 (version code 1005012)
- Adapter dependencies: pillow
- Restore the native 320x240 4:3 output for intros, menus, and gameplay
- Center-crop the landscape startup image to 4:3 so it is no longer squeezed
- Disable the compiled 426x240 widescreen path without stretching
- Lock the display-menu widescreen option off across all bundled ABIs

[Module notes](../games/am2r/README.md)

<a id="game-baba-is-you"></a>

### Baba Is You

Experimental · Device-tested. A signed test build cold-launched at 1280×960. Device testing found the view shifted and the right edge cropped.

- Package identifiers: `org.hempuli.baba`
- Engine: Chowdren (native ARM64)
- Recorded builds: 617.0 (617)
- Adapter dependencies: Python standard library
- 854x640 logical game view
- Full drawable output behind touch controls
- 4:3 Lua layout width
- Horizontal camera-origin adjustment
- Limitation: The rendered game remains shifted and cropped at the right edge.

[Module notes](../games/baba-is-you/README.md)

<a id="game-blasphemous"></a>

### Blasphemous

Device-tested. The maintainer recorded a physical presentation check on the development build and recognition of the archived patched state.

- Package identifiers: `com.thegamekitchen.blasphemousmobile`
- Engine: Unity IL2CPP
- Recorded builds: 1.9.0 (38)
- Adapter dependencies: unitypy
- Expanded 640x480 compositor and render textures
- 4:3 gameplay camera without changing tablet-mode detection
- 4:3 UI reference height and output quads
- Achievement popup hidden-state re-anchor

[Module notes](../games/blasphemous/README.md)

<a id="game-children-of-morta"></a>

### Children of Morta

Device-tested. Structural target tests and development-output checks are recorded. The later maintainer update records physical testing without a scene-by-scene log.

- Package identifiers: `com.playdigious.childrenofmorta`
- Engine: Unity IL2CPP
- Recorded builds: 1.1.4 (version code 41, arm64-v8a)
- Adapter dependencies: unitypy, pillow
- 4:3 gameplay camera aspect
- 4:3 menu, HUD, loading, and splash-screen CanvasScaler references
- 4:3 center-cropped Android static splash without stretching
- Isolated Firebase Analytics event cleanup while preserving FirebaseApp initialization
- Hidden More Games cross-promotion while preserving purchases and online services
- Limitation: The ARM64 library, splash and Unity object cohorts must match the audited shapes.

[Module notes](../games/children-of-morta/README.md)

<a id="game-death-road-to-canada"></a>

### Death Road to Canada

Device-tested. The historical record includes a 4:3 check and a device comparison of idle, analog and D-pad selection behavior. A cold launch restored the expected Android surface.

- Package identifiers: `com.noodlecake.drtc`
- Engine: Deathforth / SDL2
- Recorded builds: 1.8.2 (version code 57, arm64-v8a + armeabi-v7a)
- Adapter dependencies: pillow
- 480x360 logical rendering for intro, menus, gameplay, camera, and touch mapping
- 4:3 center-cropped Android splash without stretching
- Flurry analytics initialization, lifecycle, user-id, and event cleanup
- Disabled More Games website cross-promotion
- Limitation: Only audited ARM64 and ARMv7 renderer binaries are recognized.

[Module notes](../games/death-road-to-canada/README.md)

<a id="game-demo-field-survey"></a>

### Field Survey (demo)

Signed reproduction. The signed original and rebuilt 1.0 APKs ran on an Android 15 AOSP ARM64 emulator. The 1280×960 pixel comparison and reproduction instructions are in demo/README.md.

- Package identifiers: `org.android4x3.fieldsurvey`
- Engine: Android WebView / SVG
- Recorded builds: 1.0 (1)
- Adapter dependencies: Python standard library
- Preserve a 640-unit horizontal view, extend vertical coverage from 360 to 480 units and re-anchor the lower HUD.
- Limitation: This static scene demonstrates a fixed 4:3 surface. Physical handheld gameplay is untested.

[Module notes](../games/demo-field-survey/README.md)

<a id="game-dusklight"></a>

### Dusklight

Device-tested. The later verification update records a physical test. Synthetic cases exercise the nested config, optional filename normalization and protected runtime guards.

- Package identifiers: `dev.twilitrealm.dusk`
- Engine: native SDL/Aurora
- Recorded builds: 1.4.1 (10401000)
- Adapter dependencies: Python standard library
- Aurora aspect fit, GameCube menu scaling and cutscene presentation
- Normalize the known inner disc filename and config path together when both match
- Limitation: Rebuilding the nested disc archive needs additional temporary storage.
- Limitation: Recognized source-named JNI libraries are preserved for startup.

[Module notes](../games/dusklight/README.md)

<a id="game-faith"></a>

### FAITH: The Unholy Trinity

Device-tested. The maintainer recorded a physical presentation check on the development build and recognition of the archived patched state.

- Package identifiers: `com.airdorf.faiththeunholytrinityunofficialandroidportbyplayer1444`
- Engine: GameMaker (Undertale bytecode 17)
- Recorded builds: 1.0.0 (1000000)
- Adapter dependencies: undertalemodcli
- Centered 1440 x 1080 game camera without decorative side art
- Largest centered 4:3 output viewport without stretching
- Persistent touch-control visibility option, hidden by default
- Right-side touch controls migrated into the 4:3 GUI area

[Module notes](../games/faith/README.md)

<a id="game-grimvalor"></a>

### Grimvalor

Device-tested. The later maintainer update records a physical 4:3 test on the audited ARM64 build. Exact-identity native fixtures cover original, mixed and patched states.

- Package identifiers: `com.direlight.grimvalor`
- Engine: Unity IL2CPP
- Recorded builds: 1.2.13 (version code 76, arm64-v8a)
- Adapter dependencies: Python standard library
- Built-in 4:3 UI, intro, and menu selection
- Native Camera.aspect gameplay and cinematic behavior retained
- Interstitial ad request/display paths disabled
- Game analytics initialization, queueing, sending, and update paths disabled
- Limitation: A real 4:3 Android framebuffer is required; the UI selector does not create a 4:3 viewport inside a widescreen framebuffer.

[Module notes](../games/grimvalor/README.md)

<a id="game-hollow-knight"></a>

### Hollow Knight

Device-tested. The Mono 1.3.0.0 public build was reproduced and tested through setup, opening gameplay and inventory on a 1280×960 device. The maintainer confirms the off-screen rooms reported in #3 were subsequently fixed. The report does not identify the affected port or fixing revision.

- Package identifiers: `com.TeamCherry.HollowKnight`
- Engine: Unity IL2CPP / Mono
- Recorded builds: 1.5.78.11833 (IL2CPP port), 1.3.0.0 (Mono port)
- Adapter dependencies: unitypy, dnfile-mono, dncil-mono
- Expanded 4:3 world view
- 4:3 HUD placement
- 4:3 inventory fit
- Full-frame translucent inventory backdrop
- Top-edge touch-control placement
- Limitation: Room-level acceptance of other builds remains unverified. The historical issue #3 was fixed according to the maintainer.

[Module notes](../games/hollow-knight/README.md)

<a id="game-hotline-miami"></a>

### Hotline Miami

Device-tested. The maintainer recorded archived patched-state recognition and a physical presentation check for the tested GameMaker build.

- Package identifiers: `com.devolverdigital.hotlinemiami`
- Engine: GameMaker (Undertale bytecode 17)
- Recorded builds: 1.0.180 (1000180)
- Adapter dependencies: undertalemodcli
- 400 x 300 gameplay cameras and full-height 4:3 presentation
- Adaptive centered output viewport without stretching
- Expanded mobile GUI height
- Expanded darkness and lighting compositor surfaces
- Limitation: The module requires the audited GameMaker project and bytecode version.

[Module notes](../games/hotline-miami/README.md)

<a id="game-huntdown"></a>

### Huntdown

Device-tested. The maintainer recorded physical 4:3 testing on the audited build. Synthetic tests exercise original and patched renderer targets, DEX and optional source-specific data.

- Package identifiers: `com.coffeestain.huntdown`
- Engine: Unity IL2CPP
- Recorded builds: 0.1 (version code 200040, source build b200040, arm64-v8a)
- Adapter dependencies: Python standard library
- Native 320x240 4:3 logical view at 640x480 without the force169 override
- 4:3 intro and story videos use proportional vertical fit with centered side crop
- Recognized analytics login and server-send coroutines disabled opportunistically
- Recognized distributor-injected player preferences and extractor removed opportunistically
- Limitation: The target Android surface must actually be 4:3 for the computed 320x240 view and zero offsets.

[Module notes](../games/huntdown/README.md)

<a id="game-hyper-light-drifter"></a>

### Hyper Light Drifter

Experimental · Device-tested. The signed ARM64 transformation was reproduced. Device checks covered the expanded camera, opening gameplay, quit dialog and controller options. Several scenes still need work.

- Package identifiers: `com.abylight.HyperLightDrifter`
- Engine: GameMaker YYC / AArch64
- Recorded builds: 1.1.99 (1001099), arm64-v8a
- Adapter dependencies: Python standard library
- 480×360 camera, taller title room, menu and dialog layout
- Persistent controller options and two shortened startup waits
- Limitation: Map and inventory backdrops, hallucination and campfire scenes remain incomplete. ARM64 only.

[Module notes](../games/hyper-light-drifter/README.md)

<a id="game-mega-man-x-regenesis"></a>

### Mega Man X Regenesis

Device-tested. A signed developer build was installed and inspected at 1280×960 through the opening sequence, save selection, initial dialogue and 14 options rows.

- Package identifiers: `com.example.megamanxregenesis`
- Engine: Godot 4 GDScript
- Recorded builds: 1.00.82 (Android manifest 1.0.0, code 1)
- Adapter dependencies: gdre
- 384×288 viewport, preserved camera tracking footprint, reflowed HUD and menus
- Updated sparse PCK directory lengths and checksums
- Limitation: Device testing covered selected opening scenes and menus. Taller framing can reveal finite level bounds.

[Module notes](../games/mega-man-x-regenesis/README.md)

<a id="game-mina-the-hollower"></a>

### Mina the Hollower (unofficial Android port)

Experimental · Device-tested. A 1280×960 handheld ran the expanded opening scenes and the repositioned boat. The original APK rebuilt and signed on macOS. The synchronized pause animation and the revised room nameplate, Modifiers and Manual layouts still need visual verification. Full-game layout, touch and all transition variants require wider device verification.

- Package identifiers: `com.teampacheworks.minathehollower`
- Engine: Gothic ARM64 through Machismo
- Recorded builds: 1.0.0a (2), arm64-v8a
- Adapter dependencies: Python standard library
- 256×192 render canvas presented proportionally at 1280×960
- 4:3 transition bounds for wipes and fades
- Bottom-edge gameplay HUD, profile prompts and cinematic skip prompt
- Synchronized 4:3 pause and HUD slide with separate top, center, and bottom groups
- Upper-edge room nameplates, two-sided dialogue anchors, and lower boss labels
- Taller Modifiers list and Manual scrolling area with lower-edge controls
- Bottom-anchored title actions and copyright
- Tile loading and darkness coverage based on the taller display bounds
- Upper-edge map and checklist anchors
- Intro letter reveal and boat layer repositioning
- Limitation: Use the launcher’s Fit mode. Install fresh so the launcher extracts the patched game files. Back up saves if needed before removing an earlier install.
- Limitation: Later scenes, translated dialogue, and touch-only input have limited or no device coverage.

[Module notes](../games/mina-the-hollower/README.md)

<a id="game-rogue-legacy"></a>

### Rogue Legacy

Device-tested. The clean reference reached the signed post-state and installed on adopted storage. The maintainer recorded physical testing of the revised layouts.

- Package identifiers: `com.roguelegacy.port`
- Engine: .NET 8 Android / MonoGame
- Recorded builds: 1.4.1-r2 (version code 1, arm64-v8a and armeabi-v7a)
- Adapter dependencies: lz4
- Expanded-vertical 1320x990 gameplay and touch space
- Initial 4:3 metrics refresh before the first playable room
- 4:3 splash, title, jointly centered and animated options parchment and rows, and pause layouts
- Expanded map and teleporter surface on a full 1320x990 render target with correct world-grid mapping
- Full-height pause dimmer, post-scale right-aligned proportional loading gate, bottom-docked projectile edge marker, and top-anchored extended death spotlights
- Map and lineage touch-overlay artwork suppression without removing controller input
- Proportional fixed 16:9 title artwork
- Recognized porter Telegram credit and developer-promo neutralization when present
- Recognized MonoGame analog-trigger compatibility and queued-attack facing adjustments
- Limitation: Only the audited MonoGame assembly layouts are recognized.

[Module notes](../games/rogue-legacy/README.md)

<a id="game-sea-of-stars"></a>

### Sea of Stars

Device-tested. The maintainer recorded a physical presentation check on the development build and recognition of the archived patched state.

- Package identifiers: `com.playdigious.seaofstars`
- Engine: Unity IL2CPP
- Recorded builds: 3.0.60158 (version code 60158, arm64-v8a)
- Adapter dependencies: unitypy
- 640x480 gameplay while retaining the original horizontal view
- 4:3 gameplay and UI resolution-controller limits
- 4:3 mobile resolution-manager limit
- Conditional SurfaceView startup compatibility repair

[Module notes](../games/sea-of-stars/README.md)

<a id="game-shin-chan"></a>

### Shin Chan: Shiro & Coal Town

Device-tested. The maintainer recorded a physical presentation check on the development build and recognition of the archived patched state.

- Package identifiers: `com.crunchyroll.gv.shinchanshiroandcoal.game`
- Engine: Unity IL2CPP
- Recorded builds: 1.0.2 (version code 11, arm64-v8a)
- Adapter dependencies: unitypy
- Expanded 4:3 perspective gameplay view
- 4:3 title and main-menu layouts
- Proportional title-art crop
- Proportional opening-movie crop without stretching

[Module notes](../games/shin-chan/README.md)

<a id="game-silksong"></a>

### Hollow Knight: Silksong

Device-tested. The maintainer recorded a physical presentation check and archived patched-state recognition. The AArch64 camera probe also requires an executable mapping.

- Package identifiers: `com.game.silksong`
- Engine: Unity IL2CPP
- Recorded builds: 1.2.0 (version code 8)
- Adapter dependencies: unitypy
- True 4:3 camera viewport with added vertical world view
- 4:3 loading-label placement when that launcher UI is present
- Optional source-specific watermark hiding

[Module notes](../games/silksong/README.md)

<a id="game-skate-3"></a>

### Skate 3 Mobile

Device-tested. The historical public-command reproduction passed signing and all 24 native and DEX checks. The owner accepted a 16:9/4:3 gameplay comparison and confirmed the name-entry dialog above the keyboard.

- Package identifiers: `chat.buku.skate3`
- Engine: native ARM64 static recompilation / rexglue
- Recorded builds: 2.1.0 (20100)
- Adapter dependencies: Python standard library
- Vertically expanded projection and culling, proportional HUD, larger dialogs and keyboard placement
- Detach the Android touch overlay; use a physical controller
- Adjust the intro recovery timeout and restrict the movie-skip shortcut to Start
- Limitation: The off-canvas sign-up action and fixed-aspect pre-rendered assets need further layout work.
- Limitation: Use a physical controller. The adapter detaches the Android touch overlay.

[Module notes](../games/skate-3/README.md)

<a id="game-skul"></a>

### Skul: The Hero Slayer

Device-tested. The maintainer recorded a physical presentation check on the development build and recognition of the archived patched state.

- Package identifiers: `com.playdigious.skul`
- Engine: Unity IL2CPP
- Recorded builds: 1.0.13 (66)
- Adapter dependencies: unitypy
- 640x480 gameplay reference
- 1920x1440 UI reference
- Expanded 4:3 HUD safe area

[Module notes](../games/skul/README.md)

<a id="game-stalker-call-of-pripyat"></a>

### STALKER: Call of Pripyat Mobile

Device-tested. The maintainer recorded a physical 4:3 test. The settings-text revision accepts prior patched values as inputs.

- Package identifiers: `com.Death13.S.T.A.L.K.E.R.CallofPripyat`
- Engine: Unity 2021.3 IL2CPP
- Recorded builds: 0.3 (version code 1, arm64-v8a and armeabi-v7a)
- Adapter dependencies: unitypy
- 4:3 low, medium, and high render-resolution tiers
- Expanded-vertical perspective gameplay and menu cameras
- 4:3 main, pause, and author UI reference canvases
- Matching resolution labels
- Substantially larger main-menu and pause-menu settings text
- Optional guarded VK promo-button hiding
- Limitation: Settings labels are embedded in Russian in the audited build.

[Module notes](../games/stalker-call-of-pripyat/README.md)

<a id="game-streets-of-rage-4"></a>

### Streets of Rage 4

Device-tested. A public-command reproduction reached signed post-state across managed, bigfile and 17 video targets. Gameplay and filler removal were inspected at 1280×960. A subsequent nested-canvas and stage-map update passed signed post-state, installation and cold launch.

- Package identifiers: `com.playdigious.sor4`
- Engine: Xamarin/.NET MonoGame
- Recorded builds: 1.4.5 (version code 91, arm64-v8a)
- Adapter dependencies: lz4, ffprobe, ffmpeg
- Vert+ perspective camera retaining the original horizontal world view
- 4:3 render targets, preloading screen, menus, and HUD calculations
- 1920x1440 default GUI canvas and expanded camera/culling height
- Mobile top/bottom/side filler artwork suppressed at both presentation draw sites
- Title artwork and main-menu background center-cropped to fill 4:3 while controls remain width-fit
- Bottom-aligned menu legend, story controls, player prompts, cutscene skip, and loading indicators
- 1920x1440 pre-game GUI roots and nested canvases from title through character select, story, skip prompt, and loading
- Uniformly scaled and centered 4:3 stage map
- Proportional 4:3 center crop for all intro and stage videos
- Isolated More Games analytics event suppressed while Firebase services remain initialized
- Limitation: Other serialized menu roots or per-stage camera values may require follow-up adjustments.
- Limitation: Intro videos are re-encoded and require ffmpeg/ffprobe with libx264.

[Module notes](../games/streets-of-rage-4/README.md)

<a id="game-vampire-survivors"></a>

### Vampire Survivors

Device-tested. The maintainer recorded a physical presentation check on the development build and recognition of the archived patched state.

- Package identifiers: `com.poncle.vampiresurvivors`
- Engine: Unity IL2CPP
- Recorded builds: 1.15.115 (version code 64958511)
- Adapter dependencies: unitypy
- Remove the forced 16:10 UI safe area
- Prevent the translucent aspect mask from covering the 4:3 world
- Place responsive UI at the physical top and bottom edges

[Module notes](../games/vampire-survivors/README.md)

## Titles without a registered adapter

- **Brotato** · Native 4:3. The maintainer recorded native 4:3 presentation in the tested Android build. Its version and package identity were not recorded.
- **Dead Cells** · Native 4:3. The maintainer recorded native 4:3 presentation in the tested Android build. Its version and package identity were not recorded.
- **DREDGE** · Native 4:3. The maintainer recorded native 4:3 presentation in the tested Android build. Its version and package identity were not recorded.
- **Thronefall** · Native 4:3. The maintainer recorded native 4:3 presentation in the tested Android build. Its version and package identity were not recorded.
- **GRID Legends (1.1.4RC7)** · Unsupported. The tested source exited before unmodified gameplay. There is no registered display adapter.
- **Cuphead (1.0.2 (4), arm64-v8a)** · Unsupported. An opt-in research probe measured greater vertical coverage. Finite artwork, overlays and full-game presentation remain incomplete. The CLI has no registered patch.

[Verification method and historical evidence](../VERIFICATION.md)
[Historical Hollow Knight report, fixed per maintainer](https://github.com/danielbuva/android-4x3-patches/issues/3)
