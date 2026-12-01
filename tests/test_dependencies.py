from types import SimpleNamespace

from android4x3 import dependencies as deps


def test_check_requires_neither_build_tools_nor_unrelated_engines(monkeypatch):
    def unexpected(key):
        raise AssertionError(f"unexpected lookup: {key}")
    monkeypatch.setattr(deps, "_tool", unexpected)
    assert [r["id"] for r in deps.diagnose(SimpleNamespace(dependencies=()), check_only=True)] == ["python"]


def test_conditional_mono_dependencies_depend_on_apk_entries(monkeypatch):
    game = SimpleNamespace(dependencies=("dnfile-mono",))
    monkeypatch.setattr(deps.util, "find_spec", lambda _: None)
    rows = deps.diagnose(game, check_only=True)
    assert rows[-1]["conditional"] and not rows[-1]["found"]
    assert "pip install -c requirements.txt dnfile" in rows[-1]["guidance"]
    assert deps.diagnose(game, check_only=True, entries={}) == rows[:1]
    row = deps.diagnose(game, check_only=True, entries={deps.MONO_ENTRY})[-1]
    assert not row["conditional"] and not row["found"]


def test_unsigned_needs_alignment_and_no_signing_credentials(monkeypatch):
    monkeypatch.setattr(deps, "_tool", lambda key: {"id": key})
    rows = deps.diagnose(unsigned=True)
    assert [r["id"] for r in rows] == ["python", "zipalign"]


def test_reuse_existing_signing_key_does_not_require_keytool(monkeypatch, tmp_path):
    monkeypatch.setattr(deps, "_state_dir", lambda: tmp_path)
    monkeypatch.setattr(deps, "_tool", lambda key: {"id": key})
    (tmp_path / "signing.p12").touch()
    assert [r["id"] for r in deps.diagnose()] == ["python", "zipalign", "java", "apksigner"]


def test_ffmpeg_probe_checks_for_exact_encoder(monkeypatch):
    monkeypatch.setattr(deps.shutil, "which", lambda _: "/usr/bin/ffmpeg")
    monkeypatch.setattr(deps, "_probe", lambda _: (0, " V....D libx264rgb  RGB-only"))
    assert not deps._tool("ffmpeg")["found"]
    monkeypatch.setattr(deps, "_probe", lambda _: (0, " V....D libx264  H.264 / AVC"))
    assert deps._tool("ffmpeg")["found"]


def test_gdre_version_accepts_upstream_status_one_and_rejects_old_releases(monkeypatch, tmp_path):
    path = tmp_path / "gdre"
    path.touch()
    monkeypatch.setattr(deps, "discover_gdre", lambda: str(path))
    monkeypatch.setattr(deps, "_probe", lambda _: (1, "Godot RE Tools v2.6.4\n"))
    assert deps._tool("gdre")["found"]
    deps._gdre_probe.cache_clear()
    monkeypatch.setattr(deps, "_probe", lambda _: (1, "Godot RE Tools v2.6.3\n"))
    assert not deps._tool("gdre")["found"]


def test_gamemaker_diagnostics_check_the_cli_contract(monkeypatch):
    monkeypatch.setattr(deps, "find_undertale_mod_cli", lambda: "/tools/UndertaleModCli")
    monkeypatch.setattr(deps, "_probe", lambda _: (0, "load --scripts <file> --output <archive>"))
    assert deps._tool("undertalemodcli")["found"]
    monkeypatch.setattr(deps, "_probe", lambda _: (1, "Missing runtime"))
    assert not deps._tool("undertalemodcli")["found"]
