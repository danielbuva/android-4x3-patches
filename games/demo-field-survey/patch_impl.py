"""Patcher for Field Survey's versioned camera/HUD profile."""

import re
from pathlib import Path

from android4x3.errors import PatchError

ENTRY = "assets/viewport.css"
REQUIRED_ENTRIES = (ENTRY,)
HEADER = "/* Field Survey viewport v1 */"
RULE = re.compile(r"\s*(--[a-z-]+)\s*:\s*([0-9]{1,4})px\s*;")
ORIGINAL = {"--camera-top": 60, "--camera-height": 360, "--hud-y": 398}
PATCHED = {"--camera-top": 0, "--camera-height": 480, "--hud-y": 458}


def _target(name, keys, values):
    current = tuple(values[key] for key in keys)
    if current == tuple(ORIGINAL[key] for key in keys):
        state = "original"
    elif current == tuple(PATCHED[key] for key in keys):
        state = "patched"
    else:
        state = "unsupported"
    return {"name": name, "state": state}


def probe(extracted):
    path = extracted.get(ENTRY)
    if path is None or not Path(path).is_file():
        return {"state": "unsupported", "detail": "missing viewport profile"}
    with Path(path).open("rb") as stream:
        profile = stream.read(1025)
    if len(profile) > 1024 or not profile.isascii():
        return {"state": "unsupported", "detail": "expected a small ASCII viewport profile"}
    body = re.fullmatch(
        re.escape(HEADER) + r"\s*:root\s*\{([^{}]*)\}\s*", profile.decode("ascii")
    )
    if body is None:
        return {"state": "unsupported", "detail": "unknown viewport profile schema"}

    declarations = body[1].rstrip()
    pos = 0
    values = {}
    while pos < len(declarations):
        match = RULE.match(declarations, pos)
        if match is None or match[1] not in ORIGINAL:
            return {"state": "unsupported", "detail": "unknown display declaration"}
        if match[1] in values:
            return {"state": "ambiguous", "detail": "duplicate display declaration " + match[1]}
        values[match[1]] = int(match[2])
        pos = match.end()
    if values.keys() != ORIGINAL.keys():
        return {"state": "unsupported", "detail": "incomplete camera or HUD definition"}

    targets = [
        _target("Orthographic camera window", ("--camera-top", "--camera-height"), values),
        _target("Lower instrument strip", ("--hud-y",), values),
    ]
    states = {target["state"] for target in targets}
    if len(states) != 1 or "unsupported" in states:
        return {"state": "unsupported", "targets": targets, "detail": "unrecognized camera/HUD pair"}
    return {"state": targets[0]["state"], "targets": targets}


def apply(extracted, output_dir):
    state = probe(extracted)["state"]
    if state == "patched":
        return {}
    if state != "original":
        raise PatchError(f"Field Survey viewport is {state}")
    replacement = Path(output_dir) / "viewport.css"
    replacement.parent.mkdir(parents=True, exist_ok=True)
    rules = "".join(f"  {key}: {value}px;\n" for key, value in PATCHED.items())
    replacement.write_bytes((HEADER + "\n:root {\n" + rules + "}\n").encode("ascii"))
    return {ENTRY: replacement}
