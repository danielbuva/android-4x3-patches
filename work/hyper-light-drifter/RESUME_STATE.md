# Frozen release and unfinished work — 2026-09-21

User explicitly requested freezing confirmed changes, publishing, and final output workflow. Do not continue animation/scene experiments during this finalization.

Public `games/hyper-light-drifter/native` is confirmed probe13, diagnostic-free. Its library and game.droid match probe13.apk exactly. Public rebuild matches payload.hex, with no writable sections or relocations. New linker assertions reject writable data/BSS. Final candidates were rebuilt from public sources. Public known-issues section records outstanding animation and backdrop/scene limitations.

Confirmed: right-stick raises/aims/fires gun; movement independent; cursor follows right aim; gun no longer disappears diagonally upward. Toggle flicker fixed. Gameplay camera, quit dialog, title extensions good. Still standing/sliding while aiming and moving. Map/inventory content correct; separate backdrop incorrect. Hallucination overlay and campfire scene need work.

Current local `controls.c`, `ui.c`, controls ELF/bin, trace-lib.so are UNPUBLISHED experiments, newer than public release. Do NOT run refresh_public.py against these without completing/revalidating work. Public sources are authoritative frozen release.

Probe14 crashed: diagnostic static unsigned counters produced .bss in RX payload. Rolled back to probe13, corrected counters to self-owned values. Probe15 and probe16 run; user confirmed no crashes. Diagnostics must never be included in final files.

Probe15 uses exact animation_idle constant 0x1de0918 instead of movement_idle 0x1de0bc8 for animation getter. User still reports standing. Probe16 detailed logs show animation getter reached with xspd3.5/yspd0/movdis3.5, animwait0, atkwait0, attackcool0, attackNo0, walkAnimReplace0, imgspd0.5. Next hypothesis: sprite/frame overridden later or reset each frame. Probe17 adds trace wrappers for walking sprite_angle calls at 0xda42c4 and 0xda44b8 (original native sprite_angle 0x10d62e0), logs selected sprite and frame. Probe17 built but NEVER installed or tested. Both traces use private per-instance counters, not static storage.

Probe16 adds fixed_backdrop wrapper at BL 0x14022a4 (sprite3521 hallucination) and 0x13c612c (sprite3091 inventory). It centers artwork vertically +45 and adds black borders at matching fade. User confirmed menu content correct but shared backdrop occupies only left 75% of display. Screenshot probe16-map2.png confirms width~960 of1280 and uncovered right. Probe17 changes sprite3091 sx=sy and x=(480-480*sx)/2 to preserve aspect and center; NOT TESTED. Neither backdrop change is included in frozen public release.

Campfire room52 rm_IN_Drifterfire: background assets480x270 and overlay240x135. Screenshot user-134328.png shows top90 logical units blank and scene in lower270. Need center entire fixed scene/camera by45 logical units, preserving all artwork, with borders. No implemented fix. Fixed-art exceptions allowed by user; do not stretch/crop.

Other screenshots: user-134307.png hallucination leaves bottom90 uncovered; user-134447.png map. user-140401.png/map and user-140410.png/inventory show left75% backdrop. All local/private.

Relevant new decomp (native addresses +0x100000 for Ghidra):
- 13bec94.c character Draw0: gun visibility checks dir45..135 vs facedir, Char_DrawSelf at central draw, gun drawn separately.
- f4c8f0.c Char_DrawSelf.
- 15004f4.c SCREEN_Draw0: hallucination background drawn3521 at x/yView1:1; separate arbitrary bgFadeSprite stretched-to-view branch.
- 99cd7c.c abyBackground_Draw0; 9a9cd4.c SpriteCinematic_Draw0; 133672c.c BACKGROUND_Draw0; 16116b4.c Map_Draw0 (world object, not menu).
- 1191674.c ScreenSurfDraw; 1288560.c set_camera_pos simply writes globalcamx/camy and oldpositions.
- 12b338c.c HLD_view_set; 1463c7c.c SCREEN_Step1;1462c0c.c SCREEN_Step2.
- f61f18.c Char_SetSprite;11d62e0.c sprite_angle.
- SCREEN_Draw64 huge function full decompile and 60KB prefix timed out; avoid repeating unchanged. Full decompile session63798 may still run; inspect/stop if unnecessary.

Final candidate hashes and local receipts are in final-artifact-verification.json. 1655 other asset entries byte-identical; cleanup verified both variants. Source APK remains user input; task-created intermediate APKs should be removed after final copies/install. Keep analysis sources, logs, screenshots ignored for future work.

Final workflow completed: commit bd2a69b2a1e1118fdb89e19d61ceead22a12d3aa pushed to main. Mac and Windows CI run 35655735791 both passed. Both final APKs verified in an external backup drive. Final 4:3 installed on adopted storage, installed hash matches output. Original-aspect launch/title verified before replacement. Task-created intermediate APKs and idsigs removed; source.apk and future-work evidence retained.
