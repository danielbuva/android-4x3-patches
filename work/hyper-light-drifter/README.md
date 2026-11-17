# Hyper Light Drifter patch development archive

This snapshot contains experimental patch source, standalone patch payloads, build scripts,
development notes, and selected verification records. The scripts keep their original
repository-relative paths. They may require local inputs such as a user-supplied APK or
intermediate game data. Some probes were unfinished or untested. See [RESUME_STATE.md](RESUME_STATE.md)
for the state of the experiments and [the supported patch](../../games/hyper-light-drifter/README.md)
for current usage and verification. The deferred draft describes an earlier investigation.

Game packages, extracted assets and libraries, decompilation output, game screenshots,
Ghidra analysis databases, and raw device logs are omitted. Local paths and device identifiers
were removed from the archived records.

The downloaded dependencies are available upstream:

- [Ghidra 12.1.4](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.4_build)
- [UndertaleModTool at the archived revision](https://github.com/UnderminersTeam/UndertaleModTool/tree/f43e12c445c37d50dc6244caa12ccab232983f3f)

The Python environment and caches can be recreated from the repository's dependency files.
