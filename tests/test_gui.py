"""GUI entry-point regressions. Worker tests run without a window system."""

import json
import os
import queue
import threading
import time
import zipfile

import pytest

from android4x3 import cli, dependencies, gui
from android4x3.errors import ReportedPatchError


def make_input(tmp_path, make_apk, text_manifest, state):
    return make_apk(
        tmp_path / "試験 inputs" / "a game.apk",
        manifest=text_manifest("example.synthetic.game", "1.0", 42),
        entries=[("assets/patch state.bin", state, zipfile.ZIP_STORED)],
    )


@pytest.mark.parametrize(
    "marker", [b"ORIGINAL", b"PATCHED", b"ORIGINAL|PATCHED", b"UNKNOWN"]
)
def test_worker_preserves_cli_detection_and_errors(
    tmp_path,
    make_synthetic_game,
    make_apk,
    text_manifest,
    monkeypatch,
    marker,
):
    make_synthetic_game(tmp_path)
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    monkeypatch.setattr(dependencies, "diagnose", lambda game, **kwargs: [])
    apk = make_input(tmp_path, make_apk, text_manifest, marker)
    expected = {}
    message = ""
    try:
        cli.run([str(apk), "--check"], on_report=expected.update)
    except ReportedPatchError as exc:
        expected.update(exc.report)
        message = str(exc)
    events = queue.Queue()
    gui.run_job(apk, None, False, threading.Event(), events)
    kind, (report, error, _) = list(events.queue)[-1]
    assert kind == "result"
    assert error == message
    assert report == {**expected, "output_name": "synthetic-game-4x3.apk"}


def test_worker_cancels_before_alignment_and_preserves_files(
    tmp_path,
    make_synthetic_game,
    make_apk,
    text_manifest,
    monkeypatch,
):
    make_synthetic_game(tmp_path)
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    apk = make_input(tmp_path, make_apk, text_manifest, b"ORIGINAL")
    original_bytes = apk.read_bytes()
    destination = tmp_path / "new output.apk"
    cancel = threading.Event()

    class Events(queue.Queue):
        def put(self, event):
            super().put(event)
            if event == ("stage", gui.STAGES["rebuild"]):
                cancel.set()

    events = Events()
    gui.run_job(apk, destination, False, cancel, events, "synthetic-game")
    assert list(events.queue)[-1] == ("cancelled", None)
    assert not destination.exists()
    assert apk.read_bytes() == original_bytes


@pytest.fixture
def window():
    unavailable = (
        pytest.fail
        if os.getenv("ANDROID4X3_REQUIRE_NATIVE_TESTS") == "1"
        else pytest.skip
    )
    if gui.tk is None:
        unavailable("Tk is unavailable in this Python build")
    try:
        root, app = gui.create_window()
    except RuntimeError as exc:
        if isinstance(exc.__cause__, gui.tk.TclError) and "display" in str(exc).lower():
            unavailable("A window system is required for native control tests")
        raise
    yield root, app
    root.destroy()


def wait_for_job(root, app):
    limit = time.monotonic() + 20
    while app.busy:
        assert time.monotonic() < limit
        root.update()
        time.sleep(0.005)


def test_native_controls_require_tools_and_protect_existing_files(
    window,
    tmp_path,
    make_synthetic_game,
    make_apk,
    text_manifest,
    monkeypatch,
):
    root, app = window
    make_synthetic_game(tmp_path)
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    missing = [
        {
            "name": "zipalign",
            "found": False,
            "conditional": False,
            "detail": "Missing",
            "guidance": "Install Build Tools",
            "url": "https://developer.android.com/tools/zipalign",
        }
    ]
    monkeypatch.setattr(dependencies, "diagnose", lambda game, **kwargs: missing)
    apk = make_input(tmp_path, make_apk, text_manifest, b"ORIGINAL")
    assert app._open_documents(str(apk)) == "copy"
    assert app.primary.cget("text") == "Cancel"
    wait_for_job(root, app)
    assert app.facts["Game"].get() == "Synthetic Game"
    assert "zipalign" in app.status.get()
    assert app.primary.instate(["disabled"])
    app.show_details()
    assert "Install Build Tools" in app.text.get("1.0", "end")
    missing.clear()
    app.output.write_bytes(b"existing user's file")
    app.recheck()
    wait_for_job(root, app)
    assert "already exists" in app.status.get()
    assert app.primary.instate(["disabled"])
    assert app.output.read_bytes() == b"existing user's file"
    monkeypatch.setattr(
        gui.filedialog, "asksaveasfilename", lambda **kw: str(tmp_path / "résultat.apk")
    )
    app.choose_output()
    assert app.primary.instate(["!disabled"])


def test_native_controls_keep_experimental_consent_scoped_to_one_input(
    window,
    tmp_path,
    make_synthetic_game,
    make_apk,
    text_manifest,
    monkeypatch,
):
    root, app = window
    game = make_synthetic_game(tmp_path, status="experimental")
    path = game / "config.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    config["known_limitations"] = ["The right HUD edge is cropped."]
    path.write_text(json.dumps(config), encoding="utf-8")
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    monkeypatch.setattr(dependencies, "diagnose", lambda game, **kwargs: [])
    apk = make_input(tmp_path, make_apk, text_manifest, b"ORIGINAL")
    app.select_apk(apk)
    wait_for_job(root, app)
    assert app.primary.cget("text") == "Review patch…"
    responses = iter([False, True])

    def consent(title, body, **kw):
        assert config["known_limitations"][0] in body
        return next(responses)

    monkeypatch.setattr(gui.messagebox, "askyesno", consent)
    app.primary.invoke()
    assert not app.experimental
    app.primary.invoke()
    wait_for_job(root, app)
    assert app.experimental and app.primary.cget("text") == "Apply patch"
    app.select_apk(apk)
    wait_for_job(root, app)
    assert not app.experimental and app.primary.cget("text") == "Review patch…"


def test_native_unsigned_option_rechecks_tools_and_reports_alignment(
    window,
    tmp_path,
    make_synthetic_game,
    make_apk,
    text_manifest,
    monkeypatch,
):
    import shutil

    root, app = window
    make_synthetic_game(tmp_path)
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    diagnosed = []

    def diagnose(game, *, unsigned=False, **kwargs):
        diagnosed.append(unsigned)
        return []

    monkeypatch.setattr(dependencies, "diagnose", diagnose)
    monkeypatch.setattr(cli, "align_apk", shutil.copyfile)
    monkeypatch.setattr(cli, "verify_alignment", lambda path: None)
    app.select_apk(make_input(tmp_path, make_apk, text_manifest, b"ORIGINAL"))
    wait_for_job(root, app)
    app.show_details()
    app.unsigned_button.invoke()
    wait_for_job(root, app)
    assert diagnosed == [False, True]
    assert app.output.name == "synthetic-game-4x3-unsigned.apk"
    assert "must be signed" in app.signing_note.get()
    app.primary.invoke()
    wait_for_job(root, app)
    assert app.result == app.output and app.report["signed"] is False
    assert app.status.get().startswith("Unsigned APK saved.")


def test_failed_gamemaker_check_offers_upstream_setup_only(
    tmp_path, make_apk, text_manifest, monkeypatch
):
    from android4x3 import gamemaker
    from android4x3.registry import Registry

    game = Registry(cli._repo_root() / "games").by_id["faith"]
    apk = make_apk(
        tmp_path / "faith.apk",
        manifest=text_manifest(game.package_names[0]),
        entries=[("assets/game.droid", b"synthetic", zipfile.ZIP_STORED)],
    )
    monkeypatch.setattr(gamemaker, "find_undertale_mod_cli", lambda: None)
    monkeypatch.setattr(dependencies, "find_undertale_mod_cli", lambda: None)
    events = queue.Queue()
    gui.run_job(apk, None, False, threading.Event(), events)
    _, (report, error, tools) = list(events.queue)[-1]
    assert (
        report["state"] == "unsupported" and report["tool_missing"] == "UndertaleModCli"
    )
    assert "UndertaleModCli" in error
    assert [row["url"] for row in tools] == [dependencies.UMT]
    assert "ANDROID_4X3_UMT" in tools[0]["guidance"]


@pytest.mark.parametrize("mono", [False, True])
def test_missing_mono_tools_follow_the_actually_inspected_entries(
    tmp_path, make_synthetic_game, make_apk, text_manifest, monkeypatch, mono
):
    game = make_synthetic_game(tmp_path)
    path = game / "config.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    config.update(
        dependencies=["dnfile-mono"], preferred_entries=[dependencies.MONO_ENTRY]
    )
    path.write_text(json.dumps(config), encoding="utf-8")
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    monkeypatch.setattr(dependencies.util, "find_spec", lambda _: None)
    entries = [("assets/patch state.bin", b"UNKNOWN", zipfile.ZIP_STORED)]
    if mono:
        entries.append((dependencies.MONO_ENTRY, b"dummy", zipfile.ZIP_STORED))
    apk = make_apk(
        tmp_path / "game.apk",
        manifest=text_manifest("example.synthetic.game"),
        entries=entries,
    )
    events = queue.Queue()
    gui.run_job(apk, None, False, threading.Event(), events)
    _, (report, error, tools) = list(events.queue)[-1]
    assert report["state"] == "unsupported" and error
    assert [row["name"] for row in tools] == (["dnfile"] if mono else [])
