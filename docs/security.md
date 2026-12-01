# Processing an APK locally

Use a lawfully obtained APK and keep a copy of the original. Patching runs on the host. The default workflow has no upload, telemetry, device connection, installation or uninstall step.

## Input and processing limits

The common reader checks classic ZIP metadata before CRC verification and target extraction. It accepts stored and deflated members. Duplicate names, encryption, traversal paths, special filesystem entries, multi-disk archives and ZIP64 end records fail closed. It bounds the archive at 4 GiB minus two bytes, its central directory at 16 MiB, its declared expanded contents at 8 GiB, and its Android manifest at 4 MiB. These limits apply to each archive. They are processing limits, independent of a game's compatibility evidence.

The extractor creates regular files exclusively under a private work directory, validates portable paths and only extracts the adapter's configured members. Every full compatibility check streams the input through CRC validation, including unrelated members. Adapters can require additional space and memory for decoded assets. Third-party Unity, GameMaker, video and other parsers execute with the current user's permissions. For unfamiliar APKs, use an isolated account or disposable offline VM with disk and memory limits.

Each GameMaker structural or patch script gets up to 30 minutes. UndertaleModCli receives closed standard input and the patcher retains only the last 8 KiB of each output stream in memory. A timeout stops the tool and aborts the patch.

A signed build fingerprints the original non-signature members during the input integrity pass. The expected output starts with the input fingerprints. The repacker accounts for the adapter's replacement streams, declared optional-plan transformations, removals, and renames. Before publication the orchestrator compares every resulting member name, compression method and decompressed SHA-256 against this expected set. It also verifies the package and version, runs the game-specific probe on the rebuilt target bytes, checks alignment, and asks Android's signer to verify the signature. The unsigned path uses the same content and alignment checks. Actual camera behavior, controls, rendering and save compatibility require gameplay testing.

## Publication and interruption

Inputs are opened for reading. Input/output aliases and output symlinks are rejected, including with `--force`. Builds stage privately and publish only after verification. Default publication atomically fails if another job created the same output. `--force` explicitly permits replacing a different, existing output file. Cross-volume destinations may need temporary space for a complete copy. The patcher checks the input file's identity, size and modification metadata for changes during processing.

The desktop Cancel control acts at phase boundaries. A running SDK or engine operation can take time to return. CLI Ctrl+C unwinds normal temporary directories. `--keep-work` intentionally retains extracted content and build intermediates in the printed work directory, including after a failure. A hard kill, crash or power loss can leave a temporary directory behind. Avoid sharing those files or full logs, which can include personal paths and proprietary data.

## Signing keys and devices

Default signing uses a locally generated PKCS12 identity, an OS file lock for first use, and atomic publication of generated credentials. On Unix the state directory is private to the current user. On Windows the files inherit the permissions of the user's local application-data folder. Passwords are kept in local files and passed to Java by file reference. Back up the identity and both password files together and protect the backup. The project does not hold a recovery key.

Android normally requires matching signatures to update an installed package. A newly signed APK can conflict with the publisher's version. Uninstalling a game can erase its saves. Back up or export supported saves before making changes. The separate `--install-adopted` flag requests installation on an already-configured volume and verifies the reported location. Device formatting, save migration and uninstalling are manual actions.

Report failures with the game ID, version, platform, phase and sanitized error. Keep APKs, private keys, passwords and full device identifiers off public issues. [Dependency and secret audit](audit.md) · [Compatibility evidence](compatibility.md)
