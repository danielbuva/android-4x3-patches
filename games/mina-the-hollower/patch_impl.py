"""Guarded display adapter for the Machismo/Gothic ARM64 Android port."""
from __future__ import annotations

import hashlib
import struct
import zlib
from pathlib import Path

from android4x3.apk import _core_repack, open_archive
from android4x3.binary import arm64_code_ranges
from android4x3.errors import PatchError

DATA = "assets/data0"
BRIDGE = "lib/arm64-v8a/libgothic_patches.so"
GAME = "files/gamedata/Mina the Hollower.app/Contents/MacOS/MinaTheHollower"
STARTUP = "classes11.dex"
REQUIRED_ENTRIES = (DATA, BRIDGE, STARTUP)

GAME_SIZE = 17_315_296
BRIDGE_SIZE = 1_192_144
GAME_DIGESTS = (
    "24befe033a5cb47134a02a61bf0acd90bd913bfc61f166f6c005c202f31b089e",
    "40562a9c1e65693640682c0170c0dc335148d8c78f0ce57b803ed4c3f15f8c41",
)
BRIDGE_DIGESTS = (
    "b2f32ab910d328484fccc18e6f31c9595b5cce266f25ebf85cf3261e0c8b99ec",
    "1813c2da9f7687803887770be40cb4f3c80e296972a49ce317059b4ff2ea4911",
)

STARTUP_SIZE = 148_676
STARTUP_DIGESTS = (
    "90688d856fd26bc034e9ddd7684b8a95bfb4a2f14a7375ca37e7a49857f27e51",
    "cbb9d05988b374dedd3bfb6d0215e694b8e7465b838c93d9dec0923ebe68bd6a",
)
STARTUP_CALL = 0x1A226

# File offsets in exact audited native binaries. Each entry is an original and
# replacement little-endian AArch64 word, or a literal identified below.
GAME_EDITS = (
    # Retain the authored room framing and minimum zoom calculation.
    (0x9ac6c0, 0x90002368, 0x52801208),
    (0x9ac6c4, 0xbd4f1502, 0x1e270102),
    # Maintain the legacy logical camera height after storing the 4:3 projection.
    (0x9ac3d8, 0xbd013269, 0x17d9611a),
    # A branch into unused executable __TEXT padding applies the 144/192 factor.
    (0x004840, 0x00000000, 0x1e2d1000),
    (0x004844, 0x00000000, 0x1e200920),
    (0x004848, 0x00000000, 0xbd013260),
    (0x00484c, 0x00000000, 0x14269ee4),
    # Anchor the gameplay HUD to the 4:3 bottom edge.
    (0xa48960, 0x52a86208, 0x52a86808),
    (0xa489bc, 0x52a86208, 0x52a86808),
    (0xa48aec, 0x52b86208, 0x52b86808),
    (0x60b17c, 0x52b86208, 0x52b86808),
    (0x60b608, 0x52b86208, 0x52b86808),
    (0xa49fec, 0xd0001848, 0xf0ffadc8),
    (0xa49ff0, 0xfd43b501, 0xfd442901),
    # Unscaled equipment anchor, (-256.0, -192.0), in __TEXT padding.
    (0x004850, 0x00000000, 0xc3800000),
    (0x004854, 0x00000000, 0xc3400000),
    # Anchor upper and lower dialogue in the shared positioning function.
    (0x82d8ec, 0xbd19e801, 0x17df5a05),
    (0x004100, 0x00000000, 0x1e202028),
    (0x004104, 0x00000000, 0x54000100),
    (0x004108, 0x00000000, 0x900070a9),
    (0x00410c, 0x00000000, 0xbd4e9123),
    (0x004110, 0x00000000, 0x1e271004),
    (0x004114, 0x00000000, 0x1e240863),
    (0x004118, 0x00000000, 0x1e214064),
    (0x00411c, 0x00000000, 0x1e24cc63),
    (0x004120, 0x00000000, 0x1e232821),
    (0x004124, 0x00000000, 0xbd19e801),
    (0x004128, 0x00000000, 0x1420a5f2),
    # Use the bottom dialogue layout for the default NPC dialogue.
    (0x8299fc, 0x52a85208, 0x52b85208),
    (0x829a04, 0x1e210801, 0x17df6b7f),
    (0x004800, 0x00000000, 0x1e210801),
    (0x004804, 0x00000000, 0x1e221002),
    (0x004808, 0x00000000, 0x1e222821),
    (0x00480c, 0x00000000, 0x1420947f),
    # Render fading, sliding panels and tiled wipes across the full 192-line frame.
    (0xa895bc, 0x52a85208, 0x52a85808),
    (0xa8ba30, 0x52a86208, 0x52a86808),
    # Place the profile menu’s Back prompt at the new bottom edge.
    (0x789c5c, 0x0d009100, 0x17e1eaa9),
    (0x004700, 0x00000000, 0xbd4e937e),
    (0x004704, 0x00000000, 0x1e27101f),
    (0x004708, 0x00000000, 0x1e3f0bde),
    (0x00470c, 0x00000000, 0x5e0c041f),
    (0x004710, 0x00000000, 0x1e3e3bff),
    (0x004714, 0x00000000, 0xbd00011f),
    (0x004718, 0x00000000, 0x141e1552),
    # Apply the same offset to the Confirm prompt.
    (0x78a1d8, 0xfd000100, 0x17e1e952),
    (0x004720, 0x00000000, 0xbd4e937e),
    (0x004724, 0x00000000, 0x1e27101f),
    (0x004728, 0x00000000, 0x1e3f0bde),
    (0x00472c, 0x00000000, 0x5e0c041f),
    (0x004730, 0x00000000, 0x1e3e3bff),
    (0x004734, 0x00000000, 0x6e0c07e0),
    (0x004738, 0x00000000, 0xfd000100),
    (0x00473c, 0x00000000, 0x141e16a8),
    # Extend the opening letter reveal and scroll limits by 24 pixels per side.
    (0x3b1d90, 0x3c848260, 0x17f14a6c),
    (0x004740, 0x00000000, 0x3c848260),
    (0x004744, 0x00000000, 0x35000074),
    (0x004748, 0x00000000, 0x52a85408),
    (0x00474c, 0x00000000, 0xb9005268),
    (0x004750, 0x00000000, 0x140eb591),
    # Move only the Player, Mina and Boat Back layers during reading.
    (0x80cadc, 0xf9402388, 0x17dfdf21),
    (0x004760, 0x00000000, 0x900070a8),
    (0x004764, 0x00000000, 0xbd4e911e),
    (0x004768, 0x00000000, 0x1e27101f),
    (0x00476c, 0x00000000, 0x1e3f0bde),
    (0x004770, 0x00000000, 0x1e3e3800),
    (0x004774, 0x00000000, 0xf9402388),
    (0x004778, 0x00000000, 0x142020da),
    # Keep those three layers at the same offset through the next animation.
    (0x80ce70, 0x92407f48, 0x17dfde44),
    (0x004780, 0x00000000, 0x1e27101f),
    (0x004784, 0x00000000, 0x1e230bff),
    (0x004788, 0x00000000, 0x1e3f3821),
    (0x00478c, 0x00000000, 0x1e3f3842),
    (0x004790, 0x00000000, 0x92407f48),
    (0x004794, 0x00000000, 0x142021b8),
    # Shared in-game HUD baseline.
    (0xa39d10, 0x1e20298b, 0x17d729fc),
    (0x004500, 0x00000000, 0x1e20298b),
    (0x004504, 0x00000000, 0x1e27101f),
    (0x004508, 0x00000000, 0x1e2d0bff),
    (0x00450c, 0x00000000, 0x1e3f398c),
    (0x004510, 0x00000000, 0x1e3f396b),
    (0x004514, 0x00000000, 0x1428d600),
    # Apply the lower money anchor only to the player HUD caller.
    (0x60c6a0, 0x52b86208, 0x17e7dfa0),
    (0x004520, 0x00000000, 0x52b86208),
    (0x004524, 0x00000000, 0xf94007a9),
    (0x004528, 0x00000000, 0xd00051aa),
    (0x00452c, 0x00000000, 0x9115e14a),
    (0x004530, 0x00000000, 0xeb0a013f),
    (0x004534, 0x00000000, 0x52b8680a),
    (0x004538, 0x00000000, 0x1a880148),
    (0x00453c, 0x00000000, 0x1418205a),
    # Slide the game HUD from the lower to the upper safe edge when opening.
    (0x96c04c, 0x1e2b0800, 0x17da613d),
    (0x004540, 0x00000000, 0x52b86608),
    (0x004544, 0x00000000, 0x1e27011e),
    (0x004548, 0x00000000, 0x1e3e0800),
    (0x00454c, 0x00000000, 0x14259ec1),
    # Slide to the lower edge when closing.
    (0x96c250, 0x0f066461, 0x17da60c4),
    (0x004560, 0x00000000, 0x52b86608),
    (0x004564, 0x00000000, 0x1e270101),
    (0x004568, 0x00000000, 0x14259f3b),
    # Use the same travel in the shared pause transform.
    (0x96c8e8, 0x0f066461, 0x17da5f26),
    (0x004580, 0x00000000, 0x52b86608),
    (0x004584, 0x00000000, 0x1e270101),
    (0x004588, 0x00000000, 0x1425a0d9),
    # Keep the pause menu panels lined up with the animated game HUD.
    (0x96c0b4, 0xbd00a000, 0x17da613b),
    (0x0045a0, 0x00000000, 0xbd4e92be),
    (0x0045a4, 0x00000000, 0x1e27101f),
    (0x0045a8, 0x00000000, 0x1e3f0bde),
    (0x0045ac, 0x00000000, 0x1e3e3800),
    (0x0045b0, 0x00000000, 0x1e20101e),
    (0x0045b4, 0x00000000, 0x1e3e2800),
    (0x0045b8, 0x00000000, 0xbd00a000),
    (0x0045bc, 0x00000000, 0x14259ebf),
    # Same panel position when closing.
    (0x96c2c4, 0xbd00a000, 0x17da60bf),
    (0x0045c0, 0x00000000, 0xbd4e92be),
    (0x0045c4, 0x00000000, 0x1e27101f),
    (0x0045c8, 0x00000000, 0x1e3f0bde),
    (0x0045cc, 0x00000000, 0x1e3e3800),
    (0x0045d0, 0x00000000, 0x1e20101e),
    (0x0045d4, 0x00000000, 0x1e3e2800),
    (0x0045d8, 0x00000000, 0xbd00a000),
    (0x0045dc, 0x00000000, 0x14259f3b),
    # Same panel position in the shared pause transform.
    (0x96c960, 0xbd00a000, 0x17da5f20),
    (0x0045e0, 0x00000000, 0xbd4e929e),
    (0x0045e4, 0x00000000, 0x1e27101f),
    (0x0045e8, 0x00000000, 0x1e3f0bde),
    (0x0045ec, 0x00000000, 0x1e3e3800),
    (0x0045f0, 0x00000000, 0x1e20101e),
    (0x0045f4, 0x00000000, 0x1e3e2800),
    (0x0045f8, 0x00000000, 0xbd00a000),
    (0x0045fc, 0x00000000, 0x1425a0da),
    # Offset the existing mirrored left prompt border to follow the bottom group.
    (0xaeafec, 0xf809c01f, 0x17d46451),
    (0x004130, 0x00000000, 0xf809c01f),
    (0x004134, 0x00000000, 0x1e301000),
    (0x004138, 0x00000000, 0xbd00a000),
    (0x00413c, 0x00000000, 0x142b9bad),
    # Anchor footer elements on their original render parents to preserve their orientation.
    (0xaeb168, 0xf0001329, 0xb0ffa8c9),
    (0xaeb16c, 0xfd420520, 0xfd40f120),
    (0x0041e4, 0x00000000, 0xc08ccccd),
    (0xaf0754, 0x90001328, 0x90ffa8a8),
    (0xaf0758, 0xfd46ad00, 0xfd40f500),
    (0x0041e8, 0x00000000, 0xc14ccccd),
    (0x0041ec, 0x00000000, 0xc0a66666),
    (0xaf0ad0, 0x90001329, 0x90ffa8a9),
    (0xaf0ad4, 0xfd46b120, 0xfd40f920),
    (0x0041f0, 0x00000000, 0x41433333),
    (0x0041f4, 0x00000000, 0xc0cccccd),
    (0xaf0e20, 0x90001329, 0x90ffa8a9),
    (0xaf0e24, 0xfd46b520, 0xfd40fd20),
    (0x0041f8, 0x00000000, 0xc1433333),
    (0x0041fc, 0x00000000, 0xc0cccccd),
    (0xae8838, 0x90001368, 0x90ffa8e8),
    (0xae883c, 0xfd462d00, 0xfd410100),
    (0x004200, 0x00000000, 0xc0a66666),
    (0x004204, 0x00000000, 0xbfa66666),
    # Apply the footer offset when the shared formatter positions either pause text line.
    # The saved link register matches only the two pause-menu call sites.
    (0x27ec94, 0x91010020, 0x17f6157b),
    (0x27ecf4, 0x1e202900, 0x97f6156f),
    (0x27edbc, 0x1e202900, 0x97f6153d),
    (0x27ee7c, 0xfd000100, 0x97f61510),
    (0x004280, 0x00000000, 0x90005728),
    (0x004284, 0x00000000, 0x911d8108),
    (0x004288, 0x00000000, 0xeb0803df),
    (0x00428c, 0x00000000, 0x54000080),
    (0x004290, 0x00000000, 0xb0005728),
    (0x004294, 0x00000000, 0x913f9108),
    (0x004298, 0x00000000, 0xeb0803df),
    (0x00429c, 0x00000000, 0x1e301009),
    (0x0042a0, 0x00000000, 0x2f00e400),
    (0x0042a4, 0x00000000, 0x1e200d29),
    (0x0042a8, 0x00000000, 0x91010020),
    (0x0042ac, 0x00000000, 0x1409ea7b),
    (0x0042b0, 0x00000000, 0x1e202900),
    (0x0042b4, 0x00000000, 0x1e292800),
    (0x0042b8, 0x00000000, 0xd65f03c0),
    (0x0042bc, 0x00000000, 0x5e0c0401),
    (0x0042c0, 0x00000000, 0x1e292821),
    (0x0042c4, 0x00000000, 0x6e0c0420),
    (0x0042c8, 0x00000000, 0xfd000100),
    (0x0042cc, 0x00000000, 0xd65f03c0),
    # Lift the pause location bar and its adjacent currency icon and count.
    (0xaec1ec, 0x90001348, 0x90ffa8c8),
    (0xaec1f0, 0xfd466d00, 0xfd40c900),
    (0x004190, 0x00000000, 0xc1a00000),
    (0x004194, 0x00000000, 0x40f9999a),
    (0xaecd44, 0x1e220809, 0x17d45cff),
    (0x004140, 0x00000000, 0x1e220809),
    (0x004144, 0x00000000, 0x529999a8),
    (0x004148, 0x00000000, 0x72a80188),
    (0x00414c, 0x00000000, 0x1e270103),
    (0x004150, 0x00000000, 0x1e232929),
    (0x004154, 0x00000000, 0x142ba2fd),
    # Move the boss introduction label down with the enemy health bar.
    (0x5abbb0, 0xfd005008, 0x17e9616c),
    (0x004160, 0x00000000, 0xfd005008),
    (0x004164, 0x00000000, 0x52933348),
    (0x004168, 0x00000000, 0x72b80328),
    (0x00416c, 0x00000000, 0xb900a008),
    (0x004170, 0x00000000, 0x14169e91),
    # Raise the room name glyphs and both authored frame placements by 24 pixels.
    (0x56fe6c, 0x1e212861, 0x17ea51e5),
    (0x004600, 0x00000000, 0x1e212861),
    (0x004604, 0x00000000, 0x1c00007f),
    (0x004608, 0x00000000, 0x1e3f2821),
    (0x00460c, 0x00000000, 0x1415ae19),
    (0x004610, 0x00000000, 0x4019999a),
    (0x57011c, 0x528ccce8, 0x52933348),
    (0x570120, 0x72a81cc8, 0x72a82328),
    (0x5701e0, 0x528ccce8, 0x52933348),
    (0x5701e4, 0x72a81cc8, 0x72a82328),
    # Shared cinematic skip prompt and default right-aligned variant.
    (0xade1cc, 0x52b86208, 0x52b86808),
    (0xadda88, 0xd00013a8, 0xf0ffa928),
    (0xadda8c, 0xfd40f501, 0xfd436101),
    (0x0046c0, 0x00000000, 0x43800000),
    (0x0046c4, 0x00000000, 0x43400000),
    # Give tile-layer updates the 4:3 vertical extent without changing the camera state used by gameplay.
    (0xb74374, 0xfd4002c3, 0x17d240b3),
    (0x004640, 0x00000000, 0xfd4002c3),
    (0x004644, 0x00000000, 0x52955568),
    (0x004648, 0x00000000, 0x72a7f548),
    (0x00464c, 0x00000000, 0x1e27011e),
    (0x004650, 0x00000000, 0x5e0c047f),
    (0x004654, 0x00000000, 0x1e3e0bff),
    (0x004658, 0x00000000, 0x6e0c07e3),
    (0x00465c, 0x00000000, 0x142dbf47),
    # Extend the lighting grid by six 8-pixel rows, including at its lower edge.
    (0x586cec, 0xb0003e68, 0xd0ffd3e8),
    (0x586cf0, 0xfd43b501, 0xfd442901),
    (0xb678e4, 0xb0000f49, 0xb0ffa4e9),
    (0xb678e8, 0x3dc2a520, 0x3dc06920),
    (0x0041a0, 0x00000000, 0x00000022),
    (0x0041a4, 0x00000000, 0x0000001a),
    (0x0041a8, 0x00000000, 0x00000374),
    # Anchor title actions, selection artwork, copyright and press-start prompts together.
    (0xb21558, 0x528cccc8, 0x52800008),
    (0xb2155c, 0x72b80cc8, 0x72b81808),
    (0xb216fc, 0x528cccc8, 0x52800008),
    (0xb21700, 0x72b80cc8, 0x72b81808),
    (0xb217c8, 0x528cccc8, 0x52800008),
    (0xb217cc, 0x72b80cc8, 0x72b81808),
    (0xb210a8, 0x528cccc8, 0x52800008),
    (0xb210ac, 0x72b80cc8, 0x72b81808),
    (0xb21244, 0x528cccc8, 0x52800008),
    (0xb21248, 0x72b80cc8, 0x72b81808),
    (0xb1e570, 0x528cccc8, 0x52800008),
    (0xb1e574, 0x72b80cc8, 0x72b81808),
    (0xb21874, 0xf0001189, 0xf0ffa709),
    (0xb21878, 0xfd42c920, 0xfd420120),
    (0x004404, 0x00000000, 0xc1166666),
    (0xb218f8, 0xf0001189, 0xf0ffa709),
    (0xb218fc, 0xfd470120, 0xfd420520),
    (0x00440c, 0x00000000, 0xc0c00000),
    (0xb213e8, 0xf0001188, 0xf0ffa708),
    (0xb213ec, 0xfd46fd00, 0xfd420900),
    (0x004410, 0x00000000, 0xc10ccccd),
    (0x004414, 0x00000000, 0xc0000000),
    (0xb20eb0, 0x0e21d408, 0x17d38d5c),
    (0x004420, 0x00000000, 0x0e21d408),
    (0x004424, 0x00000000, 0x5e0c051e),
    (0x004428, 0x00000000, 0x52933348),
    (0x00442c, 0x00000000, 0x72a80328),
    (0x004430, 0x00000000, 0x1e27011f),
    (0x004434, 0x00000000, 0x1e3f3bde),
    (0x004438, 0x00000000, 0x6e0c07c8),
    (0x00443c, 0x00000000, 0x142c729e),
    # Extend shared lower-edge positioning for item prompts, shop dialogue, and menu prompts.
    (0x45b0a0, 0x52b85208, 0x52b85808),
    (0x45bd80, 0x52b85208, 0x52b85808),
    (0x67ca04, 0x52a85209, 0x52a85809),
    (0x7a018c, 0x52b85208, 0x52b85808),
    (0x7a2328, 0x52b85209, 0x52b85809),
    (0x875b08, 0x52a85208, 0x52a85808),
    (0x875e78, 0x52b85208, 0x52b85808),
    (0x8765ac, 0x52b85208, 0x52b85808),
    (0x879408, 0x52b85208, 0x52b85808),
    (0x8796bc, 0x52b85208, 0x52b85808),
    (0x879794, 0x52b85208, 0x52b85808),
    (0x8bd5a8, 0x52b85208, 0x52b85808),
    # Keep the weapon description frames and icon aligned with the lower text anchor.
    (0x79fe1c, 0xb0002da8, 0xb0ffc328),
    (0x79fe20, 0xfd40a900, 0xfd411100),
    (0x004220, 0x00000000, 0xc10ccccd),
    (0x004224, 0x00000000, 0xc0b33333),
    (0x7a005c, 0x90002da8, 0x90ffc328),
    (0x7a0060, 0xfd40ad00, 0xfd411500),
    (0x004228, 0x00000000, 0xc14ccccd),
    (0x00422c, 0x00000000, 0xc0b33333),
    (0x7a014c, 0x90002da9, 0x90ffc329),
    (0x7a0150, 0xfd40b120, 0xfd411920),
    (0x004230, 0x00000000, 0xc12e147b),
    (0x004234, 0x00000000, 0xc1066666),
    (0x7a23b8, 0xd0002d88, 0xd0ffc308),
    (0x7a23bc, 0xfd40b500, 0xfd411d00),
    (0x004238, 0x00000000, 0xc0b33333),
    (0x00423c, 0x00000000, 0xbdcccccd),
    (0x7a25dc, 0xbd01a001, 0x17e18719),
    (0x004240, 0x00000000, 0x52933348),
    (0x004244, 0x00000000, 0x72a80328),
    (0x004248, 0x00000000, 0x1e270102),
    (0x00424c, 0x00000000, 0x1e223821),
    (0x004250, 0x00000000, 0xbd01a001),
    (0x004254, 0x00000000, 0x141e78e3),
    # Anchor shared paged-menu titles to the upper edge.
    (0x478418, 0x52a86208, 0x52a86808),
    # Keep the shared paged-menu header frame behind the upper title.
    (0x477c18, 0x528ccce8, 0x52933348),
    (0x477c1c, 0x72a81cc8, 0x72a82328),
    # Expand the Modifiers list to ten rows, and keep the scrollbar and description in sync.
    (0x44aab8, 0x529999a8, 0x52933348),
    (0x44aabc, 0x72a81588, 0x72a81f28),
    (0x44ab14, 0x52a85288, 0x52a85e88),
    (0x44ab68, 0x52866668, 0x528cccc8),
    (0x44ab6c, 0x72b80668, 0x72b814c8),
    (0x44ac44, 0x529999a8, 0x52866668),
    (0x44ac48, 0x72b80988, 0x72b81668),
    (0x44ac50, 0x528cccc8, 0x52800008),
    (0x44ac54, 0x72b808c8, 0x72b81608),
    (0x44b868, 0x1e373002, 0x17eee29a),
    (0x0042d0, 0x00000000, 0x1e371002),
    (0x0042d4, 0x00000000, 0x1e222842),
    (0x0042d8, 0x00000000, 0x14111d65),
    (0x44bcc8, 0x11001929, 0x11002929),
    (0x44bcd4, 0x51001508, 0x51002508),
    (0x44bd88, 0x90004848, 0xb0ffddc8),
    (0x44bd8c, 0xfd41050d, 0xfd41710d),
    (0x0042e0, 0x00000000, 0x40d66666),
    (0x0042e4, 0x00000000, 0x3f866666),
    (0x44be90, 0x1e331002, 0x1e349002),
    (0x44dc74, 0x52933349, 0x528cccc9),
    (0x44dc78, 0x72a81129, 0x72a81ac9),
    # Use the full Manual height for scroll bounds and align the lower controls and footer.
    (0x3353f8, 0xfd400100, 0x97f33bc2),
    (0x37814c, 0xfd400100, 0x97f2306d),
    (0x004300, 0x00000000, 0xfd400100),
    (0x004304, 0x00000000, 0x52933349),
    (0x004308, 0x00000000, 0x72a83329),
    (0x00430c, 0x00000000, 0x4e0c1d20),
    (0x004310, 0x00000000, 0xd65f03c0),
    (0x37487c, 0x528cccc9, 0x52933349),
    (0x374880, 0x72b81cc9, 0x72b82329),
    (0x3780e8, 0xd0004eca, 0x90ffe46a),
    (0x3780ec, 0xfd46f143, 0xfd418d43),
    (0x004318, 0x00000000, 0xc0d33333),
    (0x00431c, 0x00000000, 0x3f800000),
    # Anchor the map header and checklist together, and the machine menu's currency.
    (0x3e51b0, 0x52a86208, 0x52a86808),
    (0x3e9b9c, 0x52a86208, 0x52a86808),
    (0x59c788, 0x52b86208, 0x52b86808),
    # The options submenu uses the same upper-right anchor as the skip prompt.
    (0x44ae38, 0xb0004848, 0xd0ffddc8),
    (0x44ae3c, 0xfd40f501, 0xfd436101),
    # Set up the canvas and recompute integer scaling and render-target height.
    (0x9b5c58, 0x52801208, 0x52801808),
    (0x9a1a08, 0x5291c72a, 0x5295556a),
    (0x9a1a0c, 0x72a71c6a, 0x72b5554a),
    (0x9a1a14, 0xd365fd29, 0xd367fd29),
    (0x9a1a58, 0x0b080d08, 0x0b080508),
    (0x9a1a5c, 0x531c6d14, 0x531a6514),
    (0x9a5f4c, 0x5291c72a, 0x5295556a),
    (0x9a5f50, 0x72a71c6a, 0x72b5554a),
    (0x9a5f58, 0xd365fd29, 0xd367fd29),
    (0x9a5f90, 0x0b080d08, 0x0b080508),
    (0x9a5f94, 0x531c6d08, 0x531a6508),
)

# Fit the 4:3 SDL frame inside the Android drawable while preserving its proportions.
BRIDGE_EDITS = (
    (0x008c4c, 0x2b140e80, 0x2b140680),
    (0x008c50, 0x11003c15, 0x11000c15),
    (0x008c58, 0x13047eb5, 0x13027eb5),
    (0x008d28, 0x531c6e78, 0x531e7678),
    (0x008d2c, 0x5291c720, 0x528aaac0),
    (0x008d30, 0x72a71c60, 0x72aaaaa0),
    (0x008d40, 0x9361fc00, 0x9360fc00),
)

BRIDGE_FIT_LABEL = (
    0x1a5b0,
    b'Fit (16:9 full-width letterbox)\x00',
    b'Fit (proportional 4:3)\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00',
)


def _state(data: bytes, digests: tuple[str, str], label: str) -> str:
    digest = hashlib.sha256(data).hexdigest()
    if digest == digests[0]:
        return "original"
    if digest == digests[1]:
        return "patched"
    raise PatchError(f"unexpected {label} SHA-256 for Mina 1.0.0a (2): {digest}")


def _target_bytes(extracted: dict[str, Path]) -> tuple[bytes, bytes]:
    bridge_path = extracted[BRIDGE]
    if bridge_path.stat().st_size != BRIDGE_SIZE:
        raise PatchError("unexpected size of the ARM64 Android renderer")
    with open_archive(extracted[DATA]) as archive:
        try:
            info = archive.getinfo(GAME)
        except KeyError as exc:
            raise PatchError("missing embedded ARM64 Gothic engine") from exc
        if info.file_size != GAME_SIZE:
            raise PatchError("unexpected size of the embedded ARM64 Gothic engine")
        game = archive.read(info)
    bridge = bridge_path.read_bytes()
    if game[:8] != b"\xcf\xfa\xed\xfe\x0c\x00\x00\x01":
        raise PatchError("expected an ARM64 Mach-O engine")
    return game, bridge


def _pair_state(game: bytes, bridge: bytes) -> dict:
    game_state = _state(game, GAME_DIGESTS, "Gothic engine")
    bridge_state = _state(bridge, BRIDGE_DIGESTS, "Android renderer")
    if game_state != bridge_state:
        raise PatchError("engine and renderer disagree on patch state")
    return {"state": game_state, "targets": [
        {"name": "Embedded ARM64 Gothic engine", "state": game_state},
        {"name": "Android ARM64 renderer", "state": bridge_state},
    ]}


def _startup_state(path: Path) -> tuple[str, bytes]:
    if path.stat().st_size != STARTUP_SIZE:
        raise PatchError("unexpected size of the startup activity code")
    data = path.read_bytes()
    return _state(data, STARTUP_DIGESTS, "startup activity code"), data


def _startup_patch(data: bytes) -> bytes:
    if data[STARTUP_CALL:STARTUP_CALL + 6] != bytes.fromhex("77016a032b00"):
        raise PatchError("startup call guard failed")
    result = bytearray(data)
    result[STARTUP_CALL:STARTUP_CALL + 6] = bytes(6)
    result[12:32] = hashlib.sha1(result[32:]).digest()  # Required by DEX.
    struct.pack_into("<I", result, 8, zlib.adler32(result[12:]))
    if _state(result, STARTUP_DIGESTS, "startup activity code") != "patched":
        raise PatchError("unexpected startup code after rebuilding DEX integrity fields")
    return bytes(result)


def probe(extracted: dict[str, Path]) -> dict:
    try:
        report = _pair_state(*_target_bytes(extracted))
        startup, _ = _startup_state(extracted[STARTUP])
        if report["state"] == "patched" and startup != "patched":
            raise PatchError("startup activity code does not match the patched build")
        return report
    except (OSError, PatchError) as exc:
        return {"state": "unsupported", "detail": str(exc), "targets": []}


def _apply_words(data: bytes, edits: tuple[tuple[int, int, int], ...]) -> bytes:
    result = bytearray(data)
    for offset, original, replacement in edits:
        actual, = struct.unpack_from("<I", result, offset)
        if actual != original:
            raise PatchError(f"native instruction guard failed at {offset:#x}")
        struct.pack_into("<I", result, offset, replacement)
    return bytes(result)


def apply(extracted: dict[str, Path], output_dir: Path) -> dict[str, Path]:
    game, bridge = _target_bytes(extracted)
    initial = _pair_state(game, bridge)["state"]
    startup, code_bytes = _startup_state(extracted[STARTUP])
    if initial == "patched":
        if startup != "patched":
            raise PatchError("startup activity code does not match the patched build")
        return {}
    code = arm64_code_ranges(bridge)
    if any(not any(span.start <= offset < span.end - 3 for span in code)
           for offset, _, _ in BRIDGE_EDITS):
        raise PatchError("renderer patch site is outside executable code")

    patched_game = _apply_words(game, GAME_EDITS)
    bridge_with_words = _apply_words(bridge, BRIDGE_EDITS)
    label_offset, old_label, new_label = BRIDGE_FIT_LABEL
    end = label_offset + len(old_label)
    if bridge_with_words[label_offset:end] != old_label:
        raise PatchError("renderer Fit description guard failed")
    patched_bridge = bridge_with_words[:label_offset] + new_label + bridge_with_words[end:]
    if _pair_state(patched_game, patched_bridge)["state"] != "patched":
        raise PatchError("native patch output did not match the audited build")

    output_dir.mkdir(parents=True, exist_ok=True)
    engine_path = output_dir / "engine.bin"
    engine_path.write_bytes(patched_game)
    data_path = output_dir / "data0"
    bridge_path = output_dir / "renderer.so"
    _core_repack(extracted[DATA], data_path, {GAME: engine_path})
    bridge_path.write_bytes(patched_bridge)
    replacements = {DATA: data_path, BRIDGE: bridge_path}
    if startup == "original":
        startup_path = output_dir / STARTUP
        startup_path.write_bytes(_startup_patch(code_bytes))
        replacements[STARTUP] = startup_path
    return replacements
