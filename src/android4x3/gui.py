"""Small Tk front end for the same checked, transactional workflow as the CLI."""

from __future__ import annotations

import argparse
import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, font, messagebox, ttk
except ImportError:
    tk = None


STAGES = {
    "check": "Checking the input archive",
    "probe": "Inspecting patch targets",
    "apply": "Applying the 4:3 patch",
    "rebuild": "Rebuilding the APK",
    "align": "Aligning the APK",
    "sign": "Signing and checking the signature",
    "verify": "Verifying the rebuilt APK",
    "publish": "Saving the verified APK",
}


class Cancelled(Exception):
    """Raised by the GUI worker at an engine checkpoint before publication."""


def run_job(
    source, output, experimental, cancelled, events, game_id=None, unsigned=False
):
    """Run on a worker. Only the event-loop thread accesses Tk objects."""

    def stage(name):
        if cancelled.is_set():
            raise Cancelled()
        events.put(("stage", STAGES.get(name, name)))

    args = [str(source), "--json"]
    if output is None:
        args.append("--check")
    else:
        args.extend(["--output", str(output)])
    if game_id is not None:
        args.extend(["--game", game_id])
    if unsigned:
        args.append("--unsigned")
    if experimental:
        args.append("--allow-experimental")

    report = {}
    error = ""
    try:
        from . import cli
        from .dependencies import diagnose
        from .errors import PatchError
        from .registry import Registry

        stage("check")
        try:
            cli.run(args, on_stage=stage, on_report=report.update)
        except (PatchError, OSError, ValueError) as exc:
            error = str(exc)
            report.update(getattr(exc, "report", {}))

        tools = []
        game_id = report.get("game_id")
        if output is None and game_id:
            config = Registry(cli._repo_root() / "games").by_id[game_id]
            output_name = Path(config.output_name)
            report["output_name"] = (
                (output_name.stem + "-unsigned.apk") if unsigned else output_name.name
            )
            pending_consent = report.get("experimental") and not experimental
            state = report.get("state")
            if not pending_consent and state in {
                "original",
                "unchecked",
                "unsupported",
            }:
                stage("Checking local tools")
                tools = diagnose(
                    config,
                    unsigned=unsigned,
                    check_only=bool(error),
                    entries=report.get("dependency_entries"),
                )
                if error:
                    # Signing tools cannot explain a failed read-only compatibility check.
                    tools = [
                        row
                        for row in tools
                        if not row["found"] and not row["conditional"]
                    ]
            if cancelled.is_set():
                raise Cancelled()
        events.put(("result", (report, error, tools)))
    except Cancelled:
        events.put(("cancelled", None))
    except Exception as exc:  # noqa: BLE001 - worker boundary must notify Tk on failure
        # A toolkit/import failure must still return the controls to the user.
        events.put(("result", (report, str(exc) or type(exc).__name__, [])))


def output_problem(source: Path, output: Path) -> str:
    try:
        same_file = source.resolve() == output.resolve()
    except (OSError, RuntimeError):
        return "Cannot resolve the output path. Choose a different location."
    if same_file:
        return "Choose a separate file for the patched APK."
    if output.exists() or output.is_symlink():
        return "That output already exists. Choose a new filename."
    return ""


def open_folder(path: Path) -> None:
    folder = str(path.parent.resolve())
    if os.name == "nt":
        os.startfile(folder)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", folder])


def _output_label(source: Path, output: Path) -> str:
    if source.parent == output.parent:
        return f"{output.name}  (beside input APK)"
    return _display_path(output)


def _display_path(path: Path) -> str:
    try:
        return str(Path("~") / path.relative_to(Path.home()))
    except ValueError:
        return str(path)


class PatchWindow:
    def __init__(self, root):
        self.root = root
        root.title("Android 4:3 Patches")
        self.source = self.output = self.result = None
        self.report = {}
        self.tools = []
        self.log = []
        self.busy = self.closing = self.experimental = self.publishing = False
        self.events = queue.Queue()
        self.cancelled = threading.Event()
        self.details = None
        self.unsigned = tk.BooleanVar(value=False)
        self.signing_note = tk.StringVar()
        self.error = ""

        body = ttk.Frame(root, padding=(18, 14))
        body.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        heading = "TkHeadingFont"
        wrap = font.nametofont("TkDefaultFont").measure("0") * 60
        self.input_text = tk.StringVar(value="Choose an APK to inspect")
        self.output_text = tk.StringVar()
        self.status = tk.StringVar(value="Waiting for an APK.")
        ttk.Label(body, text="Input APK", font=heading).grid(row=0, sticky="w")
        self.browse = self._file_row(
            body, 1, self.input_text, "Browse…", self.choose_input
        )
        facts = ttk.Frame(body, padding=(0, 5, 0, 4))
        facts.grid(row=2, sticky="ew")
        facts.columnconfigure(1, weight=1)
        self.facts = {}
        for n, label in enumerate(("Game", "Build", "Patch targets", "Game evidence")):
            ttk.Label(facts, text=label).grid(
                row=n, column=0, sticky="nw", padx=(0, 18), pady=2
            )
            value = self.facts[label] = tk.StringVar(value="—")
            ttk.Label(facts, textvariable=value, width=1, wraplength=wrap).grid(
                row=n, column=1, sticky="ew", pady=2
            )
        ttk.Separator(body).grid(row=3, sticky="ew", pady=(5, 12))
        ttk.Label(body, text="Output APK", font=heading).grid(row=4, sticky="w")
        self.destination = self._file_row(
            body, 5, self.output_text, "Save as…", self.choose_output
        )
        ttk.Label(
            body,
            wraplength=wrap,
            justify="left",
            textvariable=self.signing_note,
        ).grid(row=6, sticky="w", pady=(0, 10))
        ttk.Separator(body).grid(row=7, sticky="ew")
        ttk.Label(
            body, textvariable=self.status, wraplength=wrap, width=1, justify="left"
        ).grid(row=8, sticky="ew", pady=(10, 6))
        controls = ttk.Frame(body)
        controls.grid(row=9, sticky="ew")
        controls.columnconfigure(1, weight=1)
        ttk.Button(controls, text="Details…", command=self.show_details).grid(
            row=0, column=0
        )
        self.retry = ttk.Button(controls, text="Check again", command=self.recheck)
        self.retry.grid(row=0, column=2, padx=(0, 5))
        self.primary = ttk.Button(controls, command=self.primary_action)
        self.primary.grid(row=0, column=3)
        root.bind(
            "<Command-o>" if sys.platform == "darwin" else "<Control-o>",
            lambda _: self.choose_input(),
        )
        root.bind("<Escape>", lambda _: self.cancel())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self._enable_drops(body)
        self.signing_changed()
        self.refresh()
        self.browse.focus_set()
        root.update_idletasks()
        root.minsize(root.winfo_reqwidth(), root.winfo_reqheight())
        root.resizable(True, False)

    @staticmethod
    def _file_row(parent, row, variable, caption, action):
        frame = ttk.Frame(parent)
        frame.grid(row=row, sticky="ew", pady=(3, 6))
        frame.columnconfigure(0, weight=1)
        field = ttk.Entry(frame, textvariable=variable, state="readonly", width=44)
        field.grid(row=0, column=0, sticky="ew")
        button = ttk.Button(frame, text=caption, command=action, width=9)
        button.grid(row=0, column=1, padx=(6, 0))
        return button

    def _enable_drops(self, body):
        # Tk has a native file picker. System file drops require the tkdnd extension.
        try:
            from tkinterdnd2 import DND_FILES, TkinterDnD

            TkinterDnD.require(self.root)
            body.drop_target_register(DND_FILES)
            body.dnd_bind("<<Drop>>", self._drop)
            self.input_text.set("Drop an APK here or browse")
        except (ImportError, RuntimeError, tk.TclError, OSError):
            pass
        if sys.platform == "darwin":
            self.root.createcommand("::tk::mac::OpenDocument", self._open_documents)

    def _drop(self, event):
        return self._open_documents(*self.root.tk.splitlist(event.data))

    def _open_documents(self, *names):
        if self.busy:
            return "refuse_drop"
        if len(names) != 1:
            self.status.set("Choose one APK at a time.")
            return "refuse_drop"
        self.select_apk(Path(names[0]))
        return "copy"

    def choose_input(self):
        if self.busy:
            return
        name = filedialog.askopenfilename(
            parent=self.root,
            title="Open APK",
            filetypes=[("Android package", "*.apk"), ("All files", "*")],
        )
        if name:
            self.select_apk(Path(name))

    def select_apk(self, path: Path):
        if self.busy:
            return
        self.source = path.expanduser().absolute()
        self.output = self.result = None
        self.report = {}
        self.log = []
        self.tools = []
        self.error = ""
        self.experimental = False
        self.input_text.set(self.source.name)
        self.output_text.set("")
        self._show_facts()
        self.start()

    def recheck(self):
        if self.source and not self.busy:
            self.result = None
            self.start()

    def choose_output(self):
        if self.busy or self.output is None:
            return
        name = filedialog.asksaveasfilename(
            parent=self.root,
            title="Choose a new output file",
            defaultextension=".apk",
            initialdir=str(self.output.parent),
            initialfile=self.output.name,
            filetypes=[("Android package", "*.apk")],
            confirmoverwrite=False,
        )
        if name:
            self.output = Path(name)
            self.output_text.set(_output_label(self.source, self.output))
            self.result = None
            self._show_status()
            self.refresh()

    def start(self, *, patch=False):
        self.busy = True
        self.publishing = False
        self.cancelled.clear()
        self.error = ""
        self.log.append("Apply patch" if patch else "Check compatibility")
        self.status.set("Starting patch…" if patch else "Checking compatibility…")
        self.refresh()
        threading.Thread(
            target=run_job,
            args=(
                self.source,
                self.output if patch else None,
                self.experimental,
                self.cancelled,
                self.events,
                self.report.get("game_id") if patch or self.experimental else None,
                self.unsigned.get(),
            ),
            daemon=False,
        ).start()
        self.root.after(25, self.poll)

    def poll(self):
        while not self.events.empty():
            name, value = self.events.get_nowait()
            if name == "stage":
                self.publishing = value == STAGES["publish"]
                if self.log[-1:] != [value]:
                    self.log.append(value)
                if self.publishing or not self.cancelled.is_set():
                    self.status.set(value + "…")
            elif name == "cancelled":
                self.busy = False
                self.error = "Cancelled. Check again to continue."
                self.status.set(self.error)
            elif name == "result":
                self.busy = False
                report, self.error, tools = value
                if report.get("output"):
                    self.result = Path(report["output"])
                    self.report.update(report)
                else:
                    same_game = self.report.get("game_id") == report.get("game_id")
                    self.report = report
                    self.tools = tools
                    if report.get("state") != "original":
                        self.output = None
                        self.output_text.set("")
                    elif report.get("output_name") and (
                        self.output is None or not same_game
                    ):
                        self.output = self.source.with_name(report["output_name"])
                        self.output_text.set(_output_label(self.source, self.output))
                self._show_facts()
                self._show_status()
        if self.busy:
            self.root.after(45, self.poll)
        elif self.closing:
            self.root.destroy()
            return
        self.refresh()
        self._update_details()

    def _show_facts(self):
        r = self.report
        self.facts["Game"].set((r.get("game") or r.get("package") or "—")[:100])
        build = r.get("version_name") or ""
        if r.get("version_code") is not None:
            build = f"{build} (code {r['version_code']})".strip()
        self.facts["Build"].set(" ".join(build.split())[:100] or "—")
        targets = {
            "original": "Original state detected",
            "patched": "Already patched",
            "unsupported": "Unrecognized",
            "ambiguous": "Ambiguous",
        }
        if self.result:
            target = "Patched state verified in output"
        else:
            target = targets.get(r.get("state"), "—")
        records = r.get("targets") or []
        if not self.result and r.get("state") == "original" and records:
            names = [t.get("name", "") for t in records if isinstance(t, dict)]
            if (
                len(names) == len(records) <= 2
                and all(names)
                and sum(map(len, names)) <= 62
            ):
                target = "Original · " + ", ".join(names)
            else:
                target = f"Original state detected ({len(records)} target records)"
        self.facts["Patch targets"].set(target)
        evidence = r.get("evidence_label") or {
            "unsupported": "Registered as unsupported",
            "native": "Native 4:3 observed",
            "unregistered": "No registry entry",
        }.get(r.get("registry_status"), "—")
        self.facts["Game evidence"].set(evidence)

    def _missing(self):
        return [
            row for row in self.tools if not row["found"] and not row["conditional"]
        ]

    def _opt_in(self):
        return (
            self.report.get("experimental")
            and not self.experimental
            and not self.result
        )

    def _show_status(self):
        if self.result and not self.report.get("signed"):
            msg = "Unsigned APK saved. Alignment and patch targets verified."
        elif self.result:
            msg = "Signed APK saved. Alignment, signature and patch targets verified."
        elif self._opt_in():
            msg = "Experimental patch. Review its limitations before continuing."
        elif self.error:
            msg = self.error.splitlines()[0][:200]
            if self._missing():
                msg += " See Details for missing inspection tools."
        elif self.report.get("state") == "patched":
            msg = "This APK already contains the recognized 4:3 changes."
        elif self._missing():
            msg = (
                "Setup required: "
                + ", ".join(r["name"] for r in self._missing())
                + ". See Details."
            )
        elif self.output:
            msg = output_problem(self.source, self.output) or "Ready to patch."
        else:
            msg = "Choose an APK to inspect."
        self.status.set(msg)

    def signing_changed(self):
        if self.unsigned.get():
            self.signing_note.set(
                "Unsigned output must be signed before Android can install it. "
                "Use your own signing and verification workflow."
            )
        else:
            self.signing_note.set(
                "The output uses a local signing key. Android can refuse an update signed "
                "with a different key. Back up saves before uninstalling a game."
            )
        if self.source:
            self.output = None
            self.output_text.set("")
            self.recheck()

    def refresh(self):
        if self.details is not None:
            self.unsigned_button.state(["disabled" if self.busy else "!disabled"])
        self.browse.state(["disabled" if self.busy else "!disabled"])
        self.destination.state(
            [
                "!disabled"
                if self.output and not self.busy and not self.result
                else "disabled"
            ]
        )
        if self.source and not self.busy and not self.result:
            self.retry.grid()
        else:
            self.retry.grid_remove()
        text = "Apply patch"
        enabled = False
        if self.busy:
            text, enabled = (
                "Cancel",
                not self.publishing and not self.cancelled.is_set(),
            )
        elif self.result:
            text, enabled = "Open folder", True
        elif self._opt_in():
            text, enabled = "Review patch…", True
        elif self.output and self.report.get("state") == "original":
            enabled = not (
                self.error
                or self._missing()
                or output_problem(self.source, self.output)
            )
        self.primary.configure(text=text)
        self.primary.state(["!disabled" if enabled else "disabled"])

    def primary_action(self):
        if self.busy:
            self.cancel()
        elif self.result:
            try:
                open_folder(self.result)
            except OSError as exc:
                self.status.set(
                    f"Open {_display_path(self.result.parent)} in your file manager."
                )
                self.log.append(str(exc))
        elif self._opt_in():
            limits = self.report.get("known_limitations")
            summary = (
                "\n\n".join(limits)
                if limits
                else "This patch has limited verification."
            )
            if messagebox.askyesno(
                "Enable experimental patch?",
                f"{self.report['game']}\n\n{summary}\n\nAllow this patch for this APK?",
                parent=self.root,
                default="no",
            ):
                self.experimental = True
                self.recheck()
        elif self.primary.instate(["!disabled"]):
            self.start(patch=True)

    def cancel(self):
        if self.busy and not self.publishing:
            self.cancelled.set()
            self.status.set("Stopping at the next safe point…")
            self.refresh()

    def close(self):
        if self.busy:
            self.closing = True
            self.cancel()
        else:
            self.root.destroy()

    def show_details(self):
        if self.details is not None:
            self.details.lift()
            return
        self.details = tk.Toplevel(self.root)
        self.details.title("Patch details")
        self.details.transient(self.root)
        self.unsigned_button = ttk.Checkbutton(
            self.details,
            text="Create an unsigned APK for external signing",
            variable=self.unsigned,
            command=self.signing_changed,
        )
        self.unsigned_button.pack(anchor="w", padx=10, pady=(10, 0))
        self.unsigned_button.state(["disabled" if self.busy else "!disabled"])
        frame = ttk.Frame(self.details, padding=10)
        frame.pack(fill="both", expand=True)
        self.text = tk.Text(frame, height=18, width=72, wrap="word", font="TkFixedFont")
        scroll = ttk.Scrollbar(frame, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        def dismiss(_=None):
            self.details.destroy()
            self.details = None

        self.details.protocol("WM_DELETE_WINDOW", dismiss)
        self.details.bind("<Escape>", dismiss)
        self._update_details()

    def _update_details(self):
        if self.details is None:
            return
        lines = [str(self.source)] if self.source else []
        lines.extend(self.log)
        if self.error:
            lines += ["", self.error]
        if self.tools:
            lines += ["", "Local tools"]
            for tool in self.tools:
                lines.append(f"{tool['name']} — {tool['detail']}")
                if not tool["found"]:
                    lines += [tool["guidance"], tool["url"]]
        if self.report:
            lines += ["", json.dumps(self.report, ensure_ascii=False, indent=2)]
        text = "\n".join(lines) or "Select an APK to see the compatibility report."
        if self.text.get("1.0", "end-1c") != text:
            self.text.configure(state="normal")
            self.text.delete("1.0", "end")
            self.text.insert("end", text)
            self.text.configure(state="disabled")


def create_window():
    if tk is None:
        raise RuntimeError(
            "This Python lacks Tk. Use a Python installer with Tcl/Tk, or "
            "install your distribution’s matching python3-tk / python-tk package."
        )
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise RuntimeError(
            f"Cannot open a desktop window: {exc}. Run the CLI with patch.py."
        ) from exc
    return root, PatchWindow(root)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Open the Android 4:3 desktop utility."
    )
    parser.add_argument("apk", type=Path, nargs="?", help="APK to inspect on opening")
    args = parser.parse_args(argv)
    try:
        root, window = create_window()
    except RuntimeError as exc:
        parser.exit(2, f"{exc}\n")
    if args.apk:
        root.after_idle(window.select_apk, args.apk)
    root.mainloop()


if __name__ == "__main__":
    main()
