# Patch a local APK

Start with a lawfully obtained standalone APK. If the app was distributed as split APKs, supply a single installable merged APK containing the required resources and ABIs. A base split on its own may lack those entries. Keep your original somewhere safe. [Compatible builds and known limitations](docs/compatibility.md)

## Set up

1. Extract the source distribution or clone this repository. Open a terminal in that directory.
2. Use Python 3.11 or later. For a first check, run `python patch.py --check demo/field-survey.apk`. On Windows substitute `py -3` if needed.
3. Open `python gui.py`. Choose **Browse** and select the APK. Read the game, build, target state and limitations. **Details** includes tool diagnostics. File drops are available when the optional native drop extension is installed.
4. For a signed build, install the dependencies listed for the selected adapter. To see them from a terminal, use `python patch.py --doctor --game ID`. Find IDs with `python patch.py --list-games --json`. The setup guide links to the original tool publishers and explains SDK and environment discovery. [Setup](docs/setup.md)

## Build

Select a location for the new file and choose **Apply patch**. For a terminal workflow:

```sh
python patch.py --check --json "Your Game.apk"
python patch.py --output "output/My Game 4x3.apk" "Your Game.apk"
```

The existing `patch.sh`, `patch.ps1` and `patch.bat` launchers take the same arguments. Work can take several minutes and several times the input size in temporary storage. The default CLI output is under the current directory's `output/` folder. Use a new destination, or pass `--force` on the CLI to replace an existing output. The source APK remains protected.

An **original** target can be patched. **Patched** means the required changes are already present. **Unsupported** or **ambiguous** means the adapter cannot apply its transformation safely. For an experimental module, read its game guide and accept the prompt or add `--allow-experimental`. That flag preserves all target guards. Recheck a signed result independently with `python patch.py --check --json "output/My Game 4x3.apk"`.

## Installation

**Back up saves first.** Modifying an APK invalidates its original signature. The patcher generates and reuses a local signing key. An installed app signed with a different key cannot receive this APK as an update. Removing that app may erase its private data. Cloud saves and online account services depend on the game, installation and signing identity.

If you have reviewed that risk, use Android's ordinary installation flow or install a new package with `adb install "output/My Game 4x3.apk"`. Use `-r` only for an intended update signed with the same key. The desktop app builds files locally.

For a device already using an adopted SD card as primary shared storage:

```sh
python patch.py --install-adopted --device SERIAL "Your Game.apk"
```

The flag streams the signed result and checks APK, private data and primary storage placement. Signature conflicts stop installation and leave the output available. Card formatting, migration, uninstall and data clearing remain user-controlled. The Hollow Knight Mono port can cache an older extracted bundle across updates. Consult its port-specific instructions before changing storage or working with an existing save. [Hollow Knight guide](games/hollow-knight/README.md)

## Troubleshooting and automation

| Symptom | Next action |
|---|---|
| Incomplete archive, CRC error or missing entries | Verify your copy is complete and includes the required ABI/resources. |
| Unknown package or target | Check the game registry, then report the build and the rejected target. |
| Tool missing or too old | Use `--doctor --game ID` and follow the upstream setup link. Use `--check` with the doctor for inspection-only requirements. |
| Signature conflict | Verify the installed signer and your save backup before making any change on the device. |
| Interrupted job | Check the output directory and rerun with a fresh destination. A cancelled pre-publication job leaves the original intact. |
| Tool reports success but a room or HUD is cut off | Report the scene, camera position, display size, engine/port and exact build. Rendering requires visual verification. |

`--dry-run` aliases `--check`. `--json` emits a report suitable for automation, including failures. Review it before sharing, especially local paths and device identifiers. `--keep-work` deliberately retains extracted content for local debugging. `--unsigned` produces an aligned APK for a separate signing process. Use `--keystore` and the documented environment variables for a custom key. [Signing and security](docs/security.md) · [Contributing](CONTRIBUTING.md)
