# Performance on a synthetic Android APK

The desktop utility mapped a visible window in **242 ms** and used **104.8 MiB idle RSS** on an Apple M2 Pro. An empty Tk window using the same interpreter took 165 ms and 101.9 MiB. The application therefore added about 77 ms and 2.9 MiB over the native Tk/Aqua baseline on this host.

| Measured operation | Field Survey | Field Survey + 128 MiB |
|---|---:|---:|
| Input | 10,292 bytes | 134,228,152 bytes |
| Package identification | 0.10 ms | 0.09 ms |
| Full CLI compatibility check | 41.8 ms | 55.1 ms |
| Signed CLI build with final verification | 511 ms | 1,282 ms |
| Python process RSS, sampled peak | 24.0 MiB | 28.1 MiB |
| Process tree RSS including Android tooling, sampled peak | 124.1 MiB | 706.3 MiB |
| Scratch files, sampled logical peak | 37 KiB | 257.1 MiB |
| Signed output | 21,028 bytes | 134,238,830 bytes |

Launching the CLI and listing its registry took 38.6 ms. In the already open GUI, selecting the small fixture and waiting for targets **and local tool checks** took 223 ms. Clicking Apply through display of the verified result took 547 ms. CLI build timing includes fresh Python startup. The 36 ms difference includes GUI event polling and normal trial variation.

In a separate instrumented large run the sign stage consumed 1,135 ms. This stage runs Android's signer and checks the signature. Alignment took 83 ms, rebuilding took 39 ms and the adapter's edit took less than 1 ms. A one-stage timing breakdown is available in the [raw result](benchmarks.json).

The default pipeline releases each intermediate after the next stage succeeds. In the separate `--keep-work` comparison, retaining intermediates raised measured scratch use to 403,766,501 bytes. Default processing used 269,538,211 bytes, **33.2% less scratch space** on the same large input. Both outputs passed signature and target verification. The engine also hashes non-signature payloads and compares them with expected content, accounting for declared replacements.

## Distribution size

The verified portable source ZIP for revision `d03276e0699e9eecde41447ede803c5089e86251` is **1,155,958 bytes (1.10 MiB)**, including the runnable demo and recordings. Two builds using CPython 3.11.16 and zlib 1.2.12 produced SHA-256 `22ffae3ede962d195c3740809a7598f573bdfed9637dbf41f0c4d8d6b287b451`. The packaged registry, desktop launcher help and demo compatibility check ran with site packages disabled. Rebuild that exact snapshot with the [release verifier](../tools/verify_release.py).

```sh
python tools/verify_release.py --ref d03276e0699e9eecde41447ede803c5089e86251 --out dist
```

## Reproduce

The benchmark requires Python 3.11+, Android Build Tools, a JDK, and a desktop with Tk for window timings. The parent sampler uses psutil 7.2.2 in its isolated benchmark environment. Run from the repository root.

```sh
uv run --python 3.11 --script tools/benchmark.py --repeats 5 --large-mib 128 --gui
```

Omit `--gui` for a headless run. Pass `--artifact path/to/archive.zip` to record an actual release ZIP size. The benchmark uses only the repository's original demo, copies it into a private temporary workspace for padding, generates an isolated signing key and removes the workspace on exit.

Measurements were made December 1, 2026 on a 12-core Apple M2 Pro with 16 GiB RAM, local APFS, macOS 26.6.2 arm64, CPython 3.11.16, Tcl/Tk 9.0.4, Android Build Tools 36.0.0, and Homebrew OpenJDK 26.0.1. The optional file-drop wheel was absent. An occupied developer machine and warm filesystem caches are representative of repeat local use. Cold boot, mobile storage, Windows and Linux have no measurements here.

- **Timing.** Median of five trials after an unmeasured warm-up. The first build creates a disposable key. Signing timings use that existing key. Patch timings run the normal CLI in a fresh process. Identification looks up a manifest package with a resident registry. The full check also validates the archive and probes adapter targets. GUI startup begins immediately before launching Python and ends at the first idle callback observing a mapped window. Tk reports the mapped state before a compositor necessarily presents pixels. Idle RSS is sampled 500 ms later.
- **Resources.** A separate signed run samples every 10 ms plus collection time. RSS includes resident mappings and summing child RSS can count shared pages more than once. Short-lived peaks can be missed. Scratch size sums logical file lengths under the engine's temporary root, excluding the source, output directory and persistent signing key. Physical disk allocation varies by filesystem. Capacity planning should allow additional space for destination staging on another volume.
- **Inputs.** The larger APK adds one deterministic uncompressed stored asset. Both runs modify the same two layout targets. This isolates archive size and Android tool costs. Compressed Unity data, video transcoding, Godot and GameMaker conversion have different working sets.
- **Runtime dependencies.** Python with Tk can open and inspect the demo with zero third-party Python packages. Installing all optional Python engine libraries from `requirements.txt` into an empty 3.11 environment resolved 16 distributions and added 22.3 MiB (72 KiB before, 22,932 KiB after, using `uv pip install` and `du -sk`). On this machine, disk allocations reported by `du -sk` were 76.2 MiB for the full managed CPython installation, 188.3 MiB for Build Tools 36.0.0 and 380.8 MiB for the Homebrew JDK. These externally installed toolchains are shared with other applications.
