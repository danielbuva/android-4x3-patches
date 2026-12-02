# What else can change in an APK?

The maintainer confirms that the project's existing silent changes are intentional. During a normal build, matched game adapters can adjust branding, startup, controls, promotions or telemetry in addition to rendering. The utility keeps routine progress focused on compatibility and the output file. These effects matter when deciding whether to use a patch.

## Shared source-specific behavior

The repacker can recognize previously audited source-overlay assets or entry points and apply the existing cleanup as the APK is rebuilt. The optional pass is non-gating. An unfamiliar candidate, unsupported structure or exceeded inspection budget leaves that pass out. The core game's own validation still has to pass. A filename alone does not authorize replacing an entire launcher library. In particular, the audited Dusklight launcher needs its native registration code to start. The helper has specific preservation guards for that input. [Legacy helper and guards](../tools/apkvision_neutralize.py) · [Preservation tests](../tests/test_apkvision_native_safety.py)

One historical Streets of Rage 4 source variant combines overlay and signature-related startup behavior in the same wrapper. Its existing audited rule affects startup as well as branding. This is a property of that specific previously supported modified source. The compatibility catalog should not be read as a promise that all original publisher services, entitlements, signatures or save systems will work after signing a new APK. New licensing, purchase, billing or authentication bypasses are outside the project's contribution scope. [Streets of Rage 4 module notes](../games/streets-of-rage-4/README.md)

## Game-specific effects

| Game | Behavior of a recognized input |
|---|---|
| Advent Neon | The patch hides drawn mobile-control artwork while retaining input handling. Exact known runner splash images are replaced with black loading frames. |
| Children of Morta | The native recipe hides the More Games promotion and suppresses a Firebase Analytics event method. Its initialization provider and other Firebase services remain in place. |
| Death Road to Canada | The audited DEX recipe suppresses Flurry initialization, lifecycle, events and user-ID handling, and the More Games website action. These are required targets in this recipe. |
| Dusklight | When the known nested disc name and its config path agree, the patch renames the archive entry and updates the path together. It preserves the disc contents and verification setting. |
| FAITH | The patch adds a persistent touch-art visibility setting, hidden by default. Right-side controls move into the 4:3 GUI area. |
| Grimvalor | The exact native recipe disables the recognized interstitial advertising and game analytics entry points together with selecting the built-in 4:3 UI. |
| Hotline Miami | Two recognized third-party port-promotion objects can be neutralized when their complete object, sprite, event and URL signatures agree. |
| Huntdown | Recognized analytics coroutines, a distributor-supplied save extractor and its injected preferences can be neutralized. The 4:3 guard checks renderer sites independently. |
| Hyper Light Drifter | The experimental recipe shortens two startup waits and adds persistent stick/D-pad swap and aiming-stick choices. The separately invoked original-aspect companion applies the timing and controller edits with the original camera. |
| Rogue Legacy | The recipe can suppress recognized porter credits, Telegram textures/links and a first-run promotion. It also changes screen-local touch artwork, queued-attack facing, and a guarded MonoGame analog-trigger path. |
| Sea of Stars | A recognized native SurfaceView startup helper can be adjusted during an otherwise compatible build. |
| Silksong | A recognized port watermark may be hidden while rewriting the launcher bundle to reposition the loading label. The watermark alone does not trigger a rewrite. |
| Skate 3 Mobile | The recipe detaches the Android touch overlay. Use a physical controller. It extends the intro watchdog to one minute and reserves movie skipping for Start. The separate optional background packer writes a new archive from user-supplied inputs. |
| STALKER: Call of Pripyat Mobile | The recognized VK promotion button can be hidden if the Unity objects and event listener match. |
| Streets of Rage 4 | The managed patch suppresses a recognized analytics event attached to More Games. The More Games view and other Firebase initialization remain present. |

The generated catalog provides features, evidence, limits and links to the precise module sources for each title. See each adapter's guide before patching a game that depends on touch controls, online services or a particular startup sequence. [Per-game catalog](compatibility.md)

The application uses the input locally and leaves it available for comparison. Keep that original and a separate save backup. Android signing prevents the utility from producing an APK with the publisher's identity. [Installation and save guidance](../PATCHING_GUIDE.md#installation)
