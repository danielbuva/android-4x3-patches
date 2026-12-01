"""Command-line orchestrator for user-supplied APKs."""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

from . import __version__
from .apk import extract_entries, inspect_apk, repack_apk, resolve_entries, verify_zip
from .output import output_path, publish_apk
from .errors import PatchError, ReportedPatchError
from .registry import GameConfig, Registry
from .signing import align_apk, protect_signing_files, sign_apk, verify_alignment
from .install import prepare_adopted, install_adopted


VALID_STATES = {"original", "patched", "unsupported", "ambiguous"}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="android-4x3-patches",
        description="Apply a target-verified 4:3 patch to a user-supplied Android APK.",
    )
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    parser.add_argument("input_apk", nargs="?", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--check", action="store_true", help="inspect compatibility without writing")
    parser.add_argument("--dry-run", action="store_true", help="alias for --check")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    reports = parser.add_mutually_exclusive_group()
    reports.add_argument("--list-games", action="store_true", help="list registered patches and their evidence")
    reports.add_argument("--doctor", action="store_true", help="check installed tools, optionally for --game ID")
    parser.add_argument("--game", help="narrow detection to this game id; package must still match")
    parser.add_argument("--keep-work", action="store_true")
    parser.add_argument("--force", action="store_true", help="replace an existing output")
    parser.add_argument("--allow-experimental", action="store_true")
    parser.add_argument("--unsigned", action="store_true", help="produce an aligned unsigned APK")
    parser.add_argument("--install-adopted", action="store_true", help="install the signed output on the connected device's adopted primary storage")
    parser.add_argument("--device", help="ADB serial for --install-adopted when multiple devices are connected")
    parser.add_argument("--keystore", type=Path, help="custom keystore; password comes from ANDROID4X3_KEYSTORE_PASSWORD")
    return parser


def _normalize_probe(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise PatchError("game module probe did not return an object")
    state = str(value.get("state", "unsupported"))
    if state not in VALID_STATES:
        raise PatchError(f"game module returned invalid state: {state}")
    result = dict(value)
    result["state"] = state
    result.setdefault("targets", [])
    return result


def _invoke_game(config: GameConfig, action: str, function, *args):
    """Turn module/import failures into stable, user-facing patch errors."""
    try:
        return function(*args)
    except PatchError:
        raise
    except ModuleNotFoundError as exc:
        raise PatchError(
            f"{config.display_name}: {action} needs a missing Python module ({exc.name}). "
            f"Run patch.py --doctor --game {config.id} for setup instructions."
        ) from exc
    except Exception as exc:
        raise PatchError(f"{config.display_name}: {action} failed: {exc}") from exc


def _work_context(keep: bool):
    if not keep:
        return tempfile.TemporaryDirectory(prefix="android-4x3-")
    path = Path(tempfile.mkdtemp(prefix="android-4x3-work-", dir=Path.cwd()))
    print(f"Work directory: {path}", file=sys.stderr)
    return contextlib.nullcontext(str(path))


def _default_output(config: GameConfig) -> Path:
    return Path.cwd() / "output" / config.output_name


def _evidence_fields(config: GameConfig) -> dict[str, Any]:
    return {
        "kind": config.kind,
        "dependencies": list(config.dependencies),
        "tested_versions": list(config.tested_versions),
        "evidence": list(config.evidence),
        "evidence_label": config.evidence_label,
        "evidence_note": config.evidence_note,
        "known_limitations": list(config.limitations),
        "features": list(config.features),
    }


def _report_base(config: GameConfig, manifest, input_apk: Path, probe: dict[str, Any]) -> dict[str, Any]:
    return {
        "input": str(input_apk),
        "game": config.display_name,
        "game_id": config.id,
        "package": manifest.package,
        "version_name": manifest.version_name,
        "version_code": manifest.version_code,
        "engine": config.engine,
        "experimental": config.experimental,
        **_evidence_fields(config),
        "state": probe["state"],
        "targets": probe.get("targets", []),
    }


def _human(report: dict[str, Any], *, checked: bool) -> str:
    version = report.get("version_name") or "unknown"
    if report.get("version_code") is not None:
        version += f" ({report['version_code']})"
    lines = [
        f"Game detected: {report['game']}",
        f"Package: {report['package']}",
        f"Version: {version}",
        f"Registry evidence: {report['evidence_label']}",
        "",
    ]
    state = report["state"]
    if state in ("original", "patched"):
        lines.append("✓ Required 4:3 patch targets found")
    if checked:
        label = "already patched" if state == "patched" else state
        lines.append(f"Compatibility: {label}")
    elif report.get("output"):
        lines.extend(
            [
                "✓ Applied 4:3 modifications" if state == "original" else "✓ 4:3 modifications already present",
                "✓ Rebuilt and verified APK",
                "✓ Signed APK" if report.get("signed") else "✓ Aligned unsigned APK",
                "",
                "Output:",
                str(report["output"]),
            ]
        )
    for limitation in report.get("known_limitations", []):
        lines.append(f"Limitation: {limitation}")
    if report.get("installation"):
        lines.extend(["", "✓ Installed APK and private app data on adopted storage",
                      f"Device: {report['installation']['device']}",
                      f"Data: {report['installation']['data_path']}"])
    return "\n".join(lines)


def _list_games(registry: Registry, json_output: bool) -> int:
    games = [
        {
            "id": game.id,
            "name": game.display_name,
            "packages": list(game.package_names),
            "status": game.status,
            "engine": game.engine,
            **_evidence_fields(game),
        }
        for game in sorted(registry.games, key=lambda item: item.display_name.casefold())
    ]
    if json_output:
        print(json.dumps(games, indent=2, sort_keys=True))
    else:
        for game in games:
            suffix = " (experimental)" if game["status"] == "experimental" else ""
            print(f"{game['name']}{suffix}: {', '.join(game['packages'])} — {game['evidence_label']} [{game['id']}]")
    return 0


def run(
    argv: list[str] | None = None, *,
    on_report: Callable[[dict[str, Any]], None] | None = None,
    on_stage: Callable[[str], None] | None = None,
) -> int:
    stage = on_stage or (lambda _name: None)
    args = _parser().parse_args(argv)
    if args.install_adopted and (args.unsigned or args.check or args.dry_run or args.list_games):
        raise PatchError("--install-adopted requires a signed build; it cannot be combined with --unsigned, --check, --dry-run or --list-games")
    if args.device and not args.install_adopted:
        raise PatchError("--device requires --install-adopted")
    repo = _repo_root()
    registry = Registry(repo / "games")
    if args.doctor:
        if args.input_apk is not None or args.install_adopted or args.output is not None:
            raise PatchError("--doctor checks the toolchain. Select a patch with --game ID.")
        from .dependencies import doctor

        return doctor(registry, args.game, json_output=args.json,
                      check_only=args.check or args.dry_run, unsigned=args.unsigned,
                      custom_key=bool(args.keystore))
    if args.list_games:
        return _list_games(registry, args.json)
    if args.input_apk is None:
        raise PatchError("an input APK is required")
    input_apk = args.input_apk.expanduser().resolve()
    if not input_apk.is_file():
        raise PatchError(f"input APK not found: {input_apk}")
    # A target-only probe can succeed even when an unrelated archive member is
    # corrupt. Verify the complete user-supplied APK before doing any work so
    # --check is an honest preflight for the eventual rebuild.
    initial_identity = _file_identity(input_apk)
    stage("check")
    expected_payloads = verify_zip(
        input_apk, full=True, allow_signatures=True, fingerprint=not (args.check or args.dry_run)
    )
    manifest = inspect_apk(input_apk)
    config = registry.by_package.get(manifest.package)
    if config is None:
        observation = next(
            (item for item in registry.observations if manifest.package in item["package_names"]), None
        )
        message = f"unsupported package: {manifest.package}"
        if observation:
            message = f"{observation['display_name']}: {observation['note']}"
        raise ReportedPatchError(message, {
            "package": manifest.package, "version_name": manifest.version_name,
            "version_code": manifest.version_code, "state": "unsupported",
            "registry_status": observation["status"] if observation else "unregistered",
            "game": observation["display_name"] if observation else None,
            "evidence_note": observation["note"] if observation else "",
        })
    try:
        return _process_game(
            args, registry, config, manifest, input_apk, initial_identity, expected_payloads,
            on_report, stage,
        )
    except ReportedPatchError:
        raise
    except (PatchError, OSError, ValueError) as exc:
        report = _report_base(config, manifest, input_apk, {"state": "unchecked"})
        report["error"] = str(exc)
        raise ReportedPatchError(str(exc), report) from exc


def _file_identity(path: Path) -> tuple[int, int, int, int, int]:
    metadata = path.stat()
    return (metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_mtime_ns, metadata.st_ctime_ns)


def _process_game(
    args, registry, config, manifest, input_apk, initial_identity, expected_payloads,
    on_report, stage,
):
    if args.game:
        forced = registry.by_id.get(args.game)
        if forced is None:
            raise PatchError(f"unknown game id: {args.game}")
        if forced.id != config.id:
            raise PatchError(
                f"--game {forced.id} does not match APK package {manifest.package}"
            )
    if config.experimental and not args.allow_experimental:
        limits = " ".join(config.limitations) or "Read the limitations in its game guide."
        raise PatchError(
            f"{config.display_name} support is experimental. {limits} "
            "Rerun with --allow-experimental to continue."
        )

    stage("probe")
    module = _invoke_game(config, "module loading", registry.module, config)
    required = tuple(str(value) for value in module.REQUIRED_ENTRIES)
    # Known target-entry names are a performance hint, not a compatibility
    # gate. Unknown builds fall back to exhaustively scanning configured globs.
    entries = resolve_entries(input_apk, required, config.preferred_entries)
    with _work_context(args.keep_work) as work_name:
        work = Path(work_name)
        extracted = extract_entries(input_apk, entries, work / "extracted")
        probe = _normalize_probe(
            _invoke_game(config, "compatibility probe", module.probe, extracted)
        )
        if probe["state"] == "unsupported" and config.entry_globs:
            fallback_entries = resolve_entries(input_apk, required, config.entry_globs)
            additional = [entry for entry in fallback_entries if entry not in extracted]
            if additional:
                extracted.update(
                    extract_entries(input_apk, additional, work / "extracted")
                )
                probe = _normalize_probe(
                    _invoke_game(config, "compatibility probe", module.probe, extracted)
                )
        report = _report_base(config, manifest, input_apk, probe)
        if probe.get("tool_missing"):
            report["tool_missing"] = probe["tool_missing"]
        if any(key.endswith("-mono") for key in config.dependencies):
            from .dependencies import MONO_ENTRY

            report["dependency_entries"] = [MONO_ENTRY] if MONO_ENTRY in extracted else []
        if probe["state"] in ("unsupported", "ambiguous"):
            detail = probe.get("detail") or probe.get("message") or "required targets were not recognized uniquely"
            message = f"{config.display_name}: {probe['state']}: {detail}"
            report["error"] = message
            raise ReportedPatchError(message, report)

        checked = args.check or args.dry_run
        if checked:
            if _file_identity(input_apk) != initial_identity:
                raise PatchError("input APK changed during inspection; choose a stable copy and retry")
            _emit(report, on_report, args.json, checked=True)
            return 0

        adopted_device = prepare_adopted(args.device) if args.install_adopted else None

        output = output_path(input_apk, args.output or _default_output(config), force=args.force)
        protect_signing_files(output, args.keystore)
        output.parent.mkdir(parents=True, exist_ok=True)

        replacements: dict[str, Path] = {}
        if probe["state"] == "original":
            stage("apply")
            applied = _invoke_game(
                config, "patch application", module.apply, extracted, work / "patched"
            )
            if not isinstance(applied, dict):
                raise PatchError("game module apply did not return entry replacements")
            replacements = {str(entry): Path(path) for entry, path in applied.items()}
            if not replacements.keys() <= extracted.keys():
                raise PatchError("game module returned an entry outside the inspected targets")
            if not replacements:
                raise PatchError("game module reported original targets but produced no replacements")

        unsigned = work / "rebuilt-unsigned.apk"
        aligned = work / "rebuilt-aligned.apk"
        signed = work / "rebuilt-signed.apk"
        stage("rebuild")
        expected_payloads = repack_apk(
            input_apk, unsigned, replacements, repo_root=registry.games_dir.parent,
            original_payloads=expected_payloads,
        )
        verify_zip(unsigned)
        stage("align")
        align_apk(unsigned, aligned)
        if not args.keep_work:
            unsigned.unlink()
        if args.unsigned:
            final_source = aligned
        else:
            stage("sign")
            sign_apk(aligned, signed, args.keystore)
            if not args.keep_work:
                aligned.unlink()
            final_source = signed
        stage("verify")
        verify_alignment(final_source)
        actual_payloads = verify_zip(final_source, allow_signatures=not args.unsigned, fingerprint=True)
        if actual_payloads != expected_payloads:
            mismatches = sorted(
                name for name in actual_payloads.keys() | expected_payloads.keys()
                if actual_payloads.get(name) != expected_payloads.get(name)
            )
            raise PatchError(f"rebuilt APK payload verification failed for {mismatches[0]!r}")
        final_manifest = inspect_apk(final_source)
        if final_manifest != manifest:
            raise PatchError("final APK manifest identity/version changed during rebuilding")

        # Verify the core patch against the rebuilt entries before publishing.
        # Recheck the exact target entries chosen during compatibility probing;
        # do not repeat an exhaustive fallback scan after rebuilding.
        final_entries = resolve_entries(final_source, tuple(extracted), ())
        final_extracted = extract_entries(final_source, final_entries, work / "verify")
        final_probe = _normalize_probe(
            _invoke_game(config, "post-patch verification", module.probe, final_extracted)
        )
        if final_probe["state"] != "patched":
            raise PatchError(
                f"post-patch verification failed: expected patched, got {final_probe['state']}"
            )
        stage("publish")
        if _file_identity(input_apk) != initial_identity:
            raise PatchError("input APK changed during patching; choose a stable copy and retry")
        publish_apk(final_source, output, force=args.force)
        report.update(
            {
                "state": probe["state"],
                "post_state": "patched",
                "output": str(output),
                "signed": not args.unsigned,
            }
        )
        if adopted_device is not None:
            try:
                stage("install")
                report["installation"] = install_adopted(adopted_device, output, manifest.package)
            except PatchError as exc:
                report["error"] = str(exc)
                raise ReportedPatchError(str(exc), report) from exc
        _emit(report, on_report, args.json, checked=False)
        return 0


def _emit(report, callback, json_output, *, checked):
    if callback is not None:
        callback(report)
    else:
        print(json.dumps(report, indent=2, sort_keys=True) if json_output else _human(report, checked=checked))


def main() -> None:
    # A redirected Windows console may use a legacy code page. Diagnostics must
    # not crash after a successful patch because a path/checkmark is unencodable.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    try:
        raise SystemExit(run())
    except KeyboardInterrupt:
        if "--json" in sys.argv[1:]:
            print(json.dumps({"status": "cancelled", "error": "interrupted"}))
        else:
            print("Interrupted.", file=sys.stderr)
        raise SystemExit(130)
    except (PatchError, OSError, ValueError) as exc:
        if "--json" in sys.argv[1:]:
            report = dict(getattr(exc, "report", {}))
            report.setdefault("status", "error")
            report.setdefault("error", str(exc))
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
