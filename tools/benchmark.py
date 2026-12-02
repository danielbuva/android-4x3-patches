# /// script
# requires-python = ">=3.11"
# dependencies = ["psutil==7.2.2"]
# ///
"""Benchmark the checked-in Field Survey demo. psutil is used only by the sampler."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo" / "field-survey.apk"
PATCH = [sys.executable, str(ROOT / "patch.py")]
MIB = 1024 * 1024


def add_stored_asset(target: Path, size_mib: int) -> None:
    """Rebuild the demo without signing blocks, then append a stored asset."""
    with zipfile.ZipFile(DEMO) as src, zipfile.ZipFile(target, "w") as dst:
        for info in src.infolist():
            if not info.filename.startswith("META-INF/"):
                dst.writestr(info, src.read(info))
        info = zipfile.ZipInfo("assets/benchmark-padding.bin")
        with dst.open(info, "w") as pad:
            block = bytes(MIB)
            for _ in range(size_mib):
                pad.write(block)


def median_ms(fn, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - start) * 1000)
    return round(statistics.median(samples), 2)


def run(command: list[str], env: dict) -> str:
    result = subprocess.run(command, env=env, capture_output=True, text=True, cwd=ROOT)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return result.stdout


def logical_bytes(root: Path) -> int:
    total = 0
    for directory, _folders, names in os.walk(root):
        for name in names:
            try:
                total += (Path(directory) / name).stat().st_size
            except FileNotFoundError:  # Child has already cleaned this file.
                pass
    return total


def footprint(command: list[str], env: dict, scratch: Path, *, cwd: Path = ROOT) -> dict:
    import psutil

    peak_tree = peak_parent = peak_disk = 0
    with subprocess.Popen(command, env=env, cwd=cwd, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True) as child:
        proc = psutil.Process(child.pid)
        while child.poll() is None:
            try:
                parent = proc.memory_info().rss
                tree = parent
                for member in proc.children(recursive=True):
                    try:
                        tree += member.memory_info().rss
                    except psutil.NoSuchProcess:
                        pass
                peak_tree = max(peak_tree, tree)
                peak_parent = max(peak_parent, parent)
            except psutil.NoSuchProcess:
                pass
            peak_disk = max(peak_disk, logical_bytes(scratch))
            time.sleep(0.01)
        stdout, stderr = child.communicate()
    if child.returncode:
        raise RuntimeError(stderr or stdout)
    return {"sampled_parent_rss_bytes": peak_parent, "sampled_tree_rss_bytes": peak_tree,
            "sampled_scratch_bytes": peak_disk}


def gui_sample(env: dict, output: Path, *, empty_tk: bool = False) -> dict:
    """Time process creation through an idle callback after the root maps."""
    import psutil

    child_code = """
import json, sys, time
from pathlib import Path
empty_tk = sys.argv[3] == "bare"
if empty_tk:
    import tkinter
    root = tkinter.Tk()
else:
    from android4x3.gui import create_window
    root, app = create_window()
def mapped():
    if not root.winfo_ismapped():
        root.after(1, mapped)
        return
    print(time.perf_counter_ns(), flush=True)
    root.after(500, settled)
def settled():
    print(root.tk.call("info", "patchlevel"), flush=True)
    sys.stdin.readline()
    if empty_tk:
        print("{}")
        root.destroy()
        return
    source, output = map(Path, sys.argv[1:3])
    def wait_for_ui():
        deadline = time.monotonic() + 180
        while app.busy and time.monotonic() < deadline:
            root.update()
            time.sleep(0.002)
        if app.busy or app.error:
            raise RuntimeError(app.error or "GUI job timed out")
    try:
        start = time.perf_counter()
        app.select_apk(source)
        wait_for_ui()
        checked = time.perf_counter()
        app.output = output
        app.output_text.set(str(output))
        app.refresh()
        app.primary.invoke()
        wait_for_ui()
        if app.result != output:
            raise RuntimeError(app.status.get())
        end = time.perf_counter()
        print(json.dumps({"check_ms": (checked-start)*1000, "apply_ms": (end-checked)*1000}))
    except Exception as exc:
        print(json.dumps({"error": str(exc)}))
    finally:
        root.destroy()
root.after_idle(mapped)
root.mainloop()
"""
    start = time.perf_counter_ns()
    command = [sys.executable, "-c", child_code, str(DEMO), str(output), "bare" if empty_tk else "app"]
    with subprocess.Popen(command, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, cwd=ROOT, env=env, text=True) as child:
        stamp = child.stdout.readline()
        if not stamp:
            raise RuntimeError("Could not map the GUI window; check that Tk and a display are available.")
        elapsed = (int(stamp) - start) / 1_000_000
        tk_version = child.stdout.readline().strip()
        rss = psutil.Process(child.pid).memory_info().rss
        stdout, _ = child.communicate("\n", timeout=190)
        if child.returncode:
            raise RuntimeError("GUI measurement failed")
    workflow = json.loads(stdout)
    if workflow.get("error"):
        raise RuntimeError(workflow["error"])
    if not empty_tk:
        output.unlink()
    return {"mapped_ms": elapsed, "idle_rss_bytes": rss, "tk_version": tk_version, **workflow}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--large-mib", type=int, default=128)
    parser.add_argument("--gui", action="store_true", help="measure a visible desktop session")
    parser.add_argument("--artifact", type=Path, help="also measure a built release archive")
    args = parser.parse_args()
    if args.repeats < 1 or not 1 <= args.large_mib <= 1024:
        parser.error("use positive repeats and --large-mib between 1 and 1024")
    if not DEMO.is_file():
        parser.error(f"demo missing at {DEMO}; build it first with demo/build.py")

    sys.path.insert(0, str(ROOT / "src"))
    from android4x3.apk import inspect_apk
    from android4x3.registry import Registry

    result = {"python": platform.python_version(), "os": platform.platform(),
              "repeats": args.repeats, "demo_sha256": hashlib.sha256(DEMO.read_bytes()).hexdigest()}
    if args.artifact:
        result["distribution_bytes"] = args.artifact.stat().st_size
    with tempfile.TemporaryDirectory(prefix="4x3-benchmark-") as tmp:
        base = Path(tmp).resolve()
        scratch = base / "scratch"
        scratch.mkdir()
        # Isolate all signing credentials and Android/Python temporary files.
        env = dict(os.environ, TMPDIR=str(scratch), TMP=str(scratch), TEMP=str(scratch),
                   LOCALAPPDATA=str(base / "state"), XDG_DATA_HOME=str(base / "state"),
                   PYTHONPATH=str(ROOT / "src"))
        output = base / "updated.apk"
        large = base / "padded.apk"
        add_stored_asset(large, args.large_mib)
        listing = [*PATCH, "--list-games", "--json"]
        run(listing, env)
        result["cli_list_ms"] = median_ms(lambda: run(listing, env), args.repeats)
        registry = Registry(ROOT / "games")
        for label, source in [("small", DEMO), ("large", large)]:
            def identify():
                return registry.by_package[inspect_apk(source).package]
            check = [*PATCH, "--check", "--json", str(source)]
            build = [*PATCH, "--json", "--force", "-o", str(output), str(source)]
            report = json.loads(run(build, env))  # Unmeasured warm-up and key generation.
            if report.get("post_state") != "patched" or not report.get("signed"):
                raise RuntimeError("Expected a signed, re-probed output")
            stage_code = """
import json, sys, time
from android4x3.cli import run
stamps = []
def stage(name):
    stamps.append((name, time.perf_counter()))
run(sys.argv[1:], on_report=lambda _:None, on_stage=stage)
stage("done")
print(json.dumps({a:round((end-start)*1000,2) for (a,start), (_,end) in zip(stamps,stamps[1:])}))
"""
            result[label] = {
                "input_bytes": source.stat().st_size, "output_bytes": output.stat().st_size,
                "identify_ms": median_ms(identify, args.repeats),
                "check_ms": median_ms(lambda: run(check, env), args.repeats),
                "signed_build_ms": median_ms(lambda: run(build, env), args.repeats),
                **footprint(build, env, scratch),
                "stage_ms_one_run": json.loads(run([sys.executable, "-c", stage_code, *build[2:]], env)),
            }
        # Compare the default lifecycle with otherwise identical retained intermediates.
        kept = footprint([*build, "--keep-work"], env, scratch, cwd=scratch)
        result["large"]["sampled_keep_work_bytes"] = kept["sampled_scratch_bytes"]
        if args.gui:
            gui_output = base / "gui-patched.apk"
            gui_sample(env, gui_output)  # Warm page caches before the measured launches.
            samples = [gui_sample(env, gui_output) for _ in range(args.repeats)]
            bare = [gui_sample(env, gui_output, empty_tk=True) for _ in range(args.repeats)]
            result["gui"] = {
                "empty_tk_mapped_ms": round(statistics.median(s["mapped_ms"] for s in bare), 2),
                "empty_tk_idle_rss_bytes": int(statistics.median(s["idle_rss_bytes"] for s in bare)),
                "mapped_ms": round(statistics.median(s["mapped_ms"] for s in samples), 2),
                "idle_rss_bytes": int(statistics.median(s["idle_rss_bytes"] for s in samples)),
                "tk_version": samples[0]["tk_version"],
                "small_check_ms": round(statistics.median(s["check_ms"] for s in samples), 2),
                "small_apply_ms": round(statistics.median(s["apply_ms"] for s in samples), 2),
            }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
