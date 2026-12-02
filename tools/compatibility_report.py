"""Render the human-readable catalog from the same records used by the patcher."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from android4x3.registry import Registry


def render(registry: Registry) -> str:
    games = [g for g in registry.games if g.kind == "game"]
    experimental = sum(game.experimental for game in games)
    physical = sum("physical" in game.evidence for game in games)
    lines = [
        "# Compatibility catalog", "",
        "Generated from the game definitions with `python tools/compatibility_report.py`. "
        "Use `python patch.py --list-games --json` for machine-readable adapter metadata.", "",
        f"{len(games)} registered game adapters, including {experimental} experimental. "
        f"{physical} carry historical device observations with the scope stated below. "
        "The practice application and unregistered titles are counted separately.", "",
        "Package identity chooses an adapter. The target probe decides whether the supplied APK can be patched. "
        "Build numbers describe the recorded inputs. Scope and unresolved issues appear below.", "",
        "| Game | Recorded build | Evidence |", "|---|---|---|",
    ]
    for game in games:
        lines.append(f"| [{game.display_name}](#game-{game.id}) | {', '.join(game.tested_versions)} | {game.evidence_label} |")
    for game in registry.games:
        lines += ["", f'<a id="game-{game.id}"></a>', "", f"### {game.display_name}", "",
                  f"{game.evidence_label}. {game.evidence_note}", "",
                  f"- Package identifiers: {', '.join(f'`{p}`' for p in game.package_names)}",
                  f"- Engine: {game.engine}",
                  f"- Recorded builds: {', '.join(game.tested_versions)}",
                  f"- Adapter dependencies: {', '.join(game.dependencies) or 'Python standard library'}"]
        for feature in game.features:
            lines.append(f"- {feature[0].upper() + feature[1:]}")
        for limitation in game.limitations:
            lines.append(f"- Limitation: {limitation}")
        record = game.directory / "README.md"
        if record.is_file():
            lines += ["", f"[Module notes](../games/{game.id}/README.md)"]
    lines += ["", "## Titles without a registered adapter", ""]
    for item in registry.observations:
        status = "Native 4:3" if item["status"] == "native" else "Unsupported"
        build = ", ".join(item["tested_versions"])
        heading = item["display_name"] + (f" ({build})" if build else "")
        lines.append(f"- **{heading}** · {status}. {item['note']}")
    lines += ["", "[Verification method and historical evidence](../VERIFICATION.md)",
              "[Historical Hollow Knight report, fixed per maintainer](https://github.com/danielbuva/android-4x3-patches/issues/3)", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="exit nonzero if the checked-in catalog is stale")
    args = parser.parse_args()
    path = ROOT / "docs" / "compatibility.md"
    content = render(Registry(ROOT / "games"))
    if args.check:
        if path.exists() and path.read_text(encoding="utf-8") == content:
            return 0
        print("Regenerate docs/compatibility.md with python tools/compatibility_report.py", file=sys.stderr)
        return 1
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(content.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
