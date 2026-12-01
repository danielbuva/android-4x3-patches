from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

import pytest

from android4x3 import cli
from android4x3.errors import PatchError
from android4x3.registry import Registry


REPO_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_ENTRY = "assets/patch state.bin"


def _simple_align(unsigned: Path, aligned: Path) -> None:
    shutil.copy2(unsigned, aligned)


def test_cli_handles_paths_with_spaces_end_to_end(
    tmp_path: Path,
    make_synthetic_game,
    make_apk,
    text_manifest,
    monkeypatch,
    capsys,
) -> None:
    repo = tmp_path / "repository with spaces"
    make_synthetic_game(repo)
    input_apk = make_apk(
        tmp_path / "user supplied APKs" / "Synthetic Game original.apk",
        manifest=text_manifest("example.synthetic.game", "1.0 test", 10),
        entries=[(SYNTHETIC_ENTRY, b"ORIGINAL", zipfile.ZIP_STORED)],
    )
    output_apk = tmp_path / "patched output with spaces" / "Synthetic Game 4x3.apk"
    monkeypatch.setattr(cli, "_repo_root", lambda: repo)
    monkeypatch.setattr(cli, "align_apk", _simple_align)
    monkeypatch.setattr(cli, "verify_alignment", lambda _apk: None)

    status = cli.run(
        [
            str(input_apk),
            "--output",
            str(output_apk),
            "--unsigned",
        ]
    )

    assert status == 0
    assert output_apk.is_file()
    with zipfile.ZipFile(output_apk) as output:
        assert output.read(SYNTHETIC_ENTRY) == b"PATCHED"
    report = capsys.readouterr().out
    assert "Game detected: Synthetic Game" in report
    assert str(output_apk.resolve()) in report


@pytest.mark.parametrize("state", ["original", "patched", "unsupported", "ambiguous"])
def test_probe_state_convention_accepts_all_public_states(state: str) -> None:
    result = cli._normalize_probe({"state": state})

    assert result == {"state": state, "targets": []}


@pytest.mark.parametrize("result", [None, [], "original", {"state": "partial"}])
def test_probe_state_convention_rejects_invalid_results(result) -> None:
    with pytest.raises(PatchError, match="probe did not return|invalid state"):
        cli._normalize_probe(result)


def test_cli_refuses_ambiguous_targets(
    tmp_path: Path,
    make_synthetic_game,
    make_apk,
    text_manifest,
    monkeypatch,
) -> None:
    repo = tmp_path / "repo"
    make_synthetic_game(repo)
    apk = make_apk(
        tmp_path / "ambiguous.apk",
        manifest=text_manifest("example.synthetic.game"),
        entries=[(SYNTHETIC_ENTRY, b"ORIGINAL|PATCHED", zipfile.ZIP_STORED)],
    )
    monkeypatch.setattr(cli, "_repo_root", lambda: repo)

    with pytest.raises(PatchError, match="Synthetic Game: ambiguous") as failure:
        cli.run([str(apk), "--check"])

    assert failure.value.report["state"] == "ambiguous"
    assert failure.value.report["targets"][0]["state"] == "ambiguous"


def test_baba_is_you_requires_experimental_opt_in(
    tmp_path: Path,
    make_apk,
    text_manifest,
) -> None:
    registry = Registry(REPO_ROOT / "games")
    baba = registry.by_id["baba-is-you"]
    assert baba.experimental is True
    assert baba.output_name == "Baba-Is-You-experimental-4x3.apk"

    apk = make_apk(
        tmp_path / "Baba Is You.apk",
        manifest=text_manifest("org.hempuli.baba", "617.0", 617),
        entries=[
            ("lib/arm64-v8a/libChowdren.so", b"synthetic-not-game-code", zipfile.ZIP_STORED)
        ],
    )

    with pytest.raises(PatchError, match="support is experimental.*--allow-experimental"):
        cli.run([str(apk), "--check"])


def test_game_module_runtime_errors_become_stable_patch_errors(
    tmp_path: Path, make_synthetic_game
) -> None:
    repo = tmp_path / "repo"
    make_synthetic_game(repo)
    config = Registry(repo / "games").by_id["synthetic-game"]

    def fail() -> None:
        raise RuntimeError("synthetic module failure")

    with pytest.raises(
        PatchError,
        match="Synthetic Game: patch application failed: synthetic module failure",
    ):
        cli._invoke_game(config, "patch application", fail)


def test_missing_preferred_entry_falls_back_to_semantic_glob_scan(
    tmp_path: Path, make_apk, text_manifest, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    game = repo / "games" / "fallback-game"
    game.mkdir(parents=True)
    (game / "config.json").write_text(
        json.dumps(
            {
                "id": "fallback-game",
                "display_name": "Fallback Game",
                "package_names": ["org.example.fallback"],
                "status": "verified",
                "required_entries": ["assets/core.bin"],
                "preferred_entries": ["assets/bundles/tested-name.bin"],
                "entry_globs": ["assets/bundles/*.bin"],
            }
        ),
        encoding="utf-8",
    )
    (game / "patch_impl.py").write_text(
        "from pathlib import Path\n"
        "REQUIRED_ENTRIES = ('assets/core.bin',)\n"
        "TARGET = 'assets/bundles/revision-name.bin'\n"
        "def probe(extracted):\n"
        "    target = extracted.get(TARGET)\n"
        "    if target is None: return {'state': 'unsupported'}\n"
        "    return {'state': Path(target).read_text(), 'targets': [TARGET]}\n"
        "def apply(extracted, output_dir): return {}\n",
        encoding="utf-8",
    )
    apk = make_apk(
        tmp_path / "fallback.apk",
        manifest=text_manifest("org.example.fallback"),
        entries=[
            ("assets/core.bin", b"core", zipfile.ZIP_STORED),
            ("assets/bundles/revision-name.bin", b"patched", zipfile.ZIP_STORED),
        ],
    )
    monkeypatch.setattr(cli, "_repo_root", lambda: repo)

    assert cli.run(["--check", "--json", str(apk)]) == 0

    assert json.loads(capsys.readouterr().out)["state"] == "patched"


def test_main_emits_machine_readable_json_for_failures(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    missing = tmp_path / "missing.apk"
    monkeypatch.setattr(cli.sys, "argv", ["patch.py", "--json", str(missing)])

    with pytest.raises(SystemExit) as stopped:
        cli.main()

    assert stopped.value.code == 2
    captured = capsys.readouterr()
    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["status"] == "error"
    assert "input APK not found" in payload["error"]


def test_check_rejects_corrupt_unrelated_apk_entry(
    tmp_path: Path, make_apk, text_manifest
) -> None:
    apk = make_apk(
        tmp_path / "corrupt.apk",
        manifest=text_manifest("unsupported.package"),
        entries=[("assets/unrelated.bin", b"uncorrupted", zipfile.ZIP_STORED)],
    )
    data = bytearray(apk.read_bytes())
    marker = data.index(b"uncorrupted")
    data[marker] ^= 0x01
    apk.write_bytes(data)

    with pytest.raises(PatchError, match="CRC verification failed"):
        cli.run(["--check", str(apk)])


def test_cancel_before_publication_retains_output_and_input(
    tmp_path, make_synthetic_game, make_apk, text_manifest, monkeypatch
):
    repo = tmp_path / "repo"
    make_synthetic_game(repo)
    original = make_apk(
        tmp_path / "café original.apk",
        manifest=text_manifest("example.synthetic.game"),
        entries=[(SYNTHETIC_ENTRY, b"ORIGINAL", zipfile.ZIP_STORED)],
    )
    before = original.read_bytes()
    output = tmp_path / "verified earlier.apk"
    output.write_bytes(b"old output")
    stages = []

    def cancel(stage):
        stages.append(stage)
        if stage == "publish":
            raise PatchError("cancelled")

    monkeypatch.setattr(cli, "_repo_root", lambda: repo)
    monkeypatch.setattr(cli, "align_apk", _simple_align)
    monkeypatch.setattr(cli, "verify_alignment", lambda _apk: None)
    with pytest.raises(PatchError, match="cancelled"):
        cli.run([str(original), "-o", str(output), "--unsigned", "--force"], on_stage=cancel)
    assert stages == ["check", "probe", "apply", "rebuild", "align", "verify", "publish"]
    assert output.read_bytes() == b"old output"
    assert original.read_bytes() == before


def test_input_replaced_between_inspection_and_publish_is_rejected(
    tmp_path, make_synthetic_game, make_apk, text_manifest, monkeypatch
):
    repo = tmp_path / "repo"
    make_synthetic_game(repo)
    original = make_apk(
        tmp_path / "source.apk",
        manifest=text_manifest("example.synthetic.game"),
        entries=[(SYNTHETIC_ENTRY, b"ORIGINAL", zipfile.ZIP_STORED)],
    )
    target = tmp_path / "new.apk"

    def swap_input(stage):
        if stage == "publish":
            replacement = tmp_path / "another download"
            replacement.write_bytes(original.read_bytes())
            replacement.replace(original)

    monkeypatch.setattr(cli, "_repo_root", lambda: repo)
    monkeypatch.setattr(cli, "align_apk", _simple_align)
    monkeypatch.setattr(cli, "verify_alignment", lambda _apk: None)
    with pytest.raises(PatchError, match="input APK changed"):
        cli.run([str(original), "-o", str(target), "--unsigned"], on_stage=swap_input)
    assert not target.exists()


def test_changed_unrelated_payload_fails_before_publication(
    tmp_path, make_synthetic_game, make_apk, text_manifest, monkeypatch
):
    repo = tmp_path / "repo"
    make_synthetic_game(repo)
    original = make_apk(
        tmp_path / "source.apk",
        manifest=text_manifest("example.synthetic.game"),
        entries=[(SYNTHETIC_ENTRY, b"ORIGINAL", zipfile.ZIP_STORED),
                 ("assets/unrelated.bin", b"user data", zipfile.ZIP_DEFLATED)],
    )
    before = original.read_bytes()
    output = tmp_path / "never published.apk"

    def bad_align(unsigned, aligned):
        with zipfile.ZipFile(unsigned) as source, zipfile.ZipFile(aligned, "w") as target:
            for info in source.infolist():
                data = b"changed" if info.filename == "assets/unrelated.bin" else source.read(info)
                target.writestr(info, data)

    monkeypatch.setattr(cli, "_repo_root", lambda: repo)
    monkeypatch.setattr(cli, "align_apk", bad_align)
    monkeypatch.setattr(cli, "verify_alignment", lambda _apk: None)
    with pytest.raises(PatchError, match="payload verification failed for 'assets/unrelated.bin'"):
        cli.run([str(original), "-o", str(output), "--unsigned"])
    assert not output.exists()
    assert original.read_bytes() == before


@pytest.mark.parametrize("use_custom_key", [False, True])
def test_force_cannot_publish_over_signing_identity(
    tmp_path, make_synthetic_game, make_apk, text_manifest, monkeypatch, use_custom_key
):
    from android4x3 import signing
    repo = tmp_path / "repo"
    make_synthetic_game(repo)
    source = make_apk(
        tmp_path / "source.apk", manifest=text_manifest("example.synthetic.game"),
        entries=[(SYNTHETIC_ENTRY, b"ORIGINAL", zipfile.ZIP_STORED)],
    )
    key = tmp_path / ("custom identity" if use_custom_key else "signing.p12")
    key.write_bytes(b"user-owned key")
    monkeypatch.setattr(signing, "_state_dir", lambda: tmp_path)
    monkeypatch.setattr(cli, "_repo_root", lambda: repo)
    args = [str(source), "--force", "-o", str(key)]
    if use_custom_key:
        args.extend(["--keystore", str(key)])
    with pytest.raises(PatchError, match="belongs to a signing identity"):
        cli.run(args)
    assert key.read_bytes() == b"user-owned key"
