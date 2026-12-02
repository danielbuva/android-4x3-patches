"""Capture the original Field Survey fixture and public CLI. Maintainer tool only."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "demo/field-survey.apk"
CSS = "assets/viewport.css"
CHALK = "#f5f3e9"
INK = "#283633"
ACCENT = "#356b5d"


def font(size):
    options = ["SFNS.ttf", "DejaVuSans.ttf", "segoeui.ttf"]
    for name in options:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def command(work, env, args, expected=0):
    proc = subprocess.run(
        [sys.executable, str(ROOT / "patch.py"), *args], cwd=work, env=env,
        text=True, encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    if proc.returncode != expected:
        raise RuntimeError(proc.stdout)


def original_with_unknown_camera(work):
    with zipfile.ZipFile(SOURCE) as original, zipfile.ZipFile(work / "unknown.apk", "w") as result:
        for member in original.infolist():
            contents = original.read(member)
            if member.filename == CSS:
                contents = contents.replace(b"360px", b"359px")
            result.writestr(member, contents)


def screenshot(chromium, work, apk, name):
    # Only open the project's own scene. Never navigate to HTML from a user APK.
    directory = work / name
    directory.mkdir()
    with zipfile.ZipFile(apk) as archive:
        scene = archive.read("assets/scene.html")
        if scene != (ROOT / "demo/assets/scene.html").read_bytes():
            raise ValueError("Captured scene differs from the original demo artwork.")
        (directory / "scene.html").write_bytes(scene)
        (directory / "viewport.css").write_bytes(archive.read(CSS))
    target = directory / "capture.png"
    subprocess.run(
        [chromium, "--headless", "--disable-gpu", "--hide-scrollbars",
         "--force-device-scale-factor=1", "--window-size=640,480",
         "--user-data-dir=" + str(directory / "profile"), "--screenshot=" + str(target),
         (directory / "scene.html").as_uri()], check=True, stdout=subprocess.DEVNULL,
    )
    return Image.open(target).convert("RGB")


def comparison(before, after, source_label):
    canvas = Image.new("RGB", (1312, 554), CHALK)
    draw = ImageDraw.Draw(canvas)
    for x, title, scene in [(12, "Original", before), (660, "Patched", after)]:
        draw.text((x, 8), title, font=font(22), fill=INK)
        canvas.paste(scene.resize((640, 480), Image.Resampling.LANCZOS), (x, 42))
    draw.text((12, 529), "Field Survey   /   " + source_label, font=font(15), fill=INK)
    draw.text((660, 529), "640 × 360 → 640 × 480 world units   ·   horizontal framing preserved",
              font=font(15), fill=INK)
    return canvas


def movie(work, args, before, after, label):
    """Overlay continuous native window footage onto the matched app screenshots."""
    phases = [
        ("Recognize the APK", before,
         "The original camera shows 360 vertical units. The planet and supply crate are outside its frame."),
        ("Apply and sign", before,
         "The patcher changes the camera and HUD, then rebuilds and signs a separate APK."),
        ("Verify the result", after,
         "The station keeps its position and scale. The planet and supply crate enter the 480-unit frame."),
        ("Reject an unknown revision", after,
         "A 359-unit camera fails target validation. The verified output remains available."),
    ]
    inputs = ["ffmpeg", "-v", "error", "-y", "-i", str(args.gui_recording)]
    for index, (heading, scene, caption) in enumerate(phases):
        canvas = Image.new("RGB", (1280, 542), CHALK)
        draw = ImageDraw.Draw(canvas)
        draw.text((14, 10), heading, fill=INK, font=font(24))
        draw.text((1266, 16), "Field Survey   /   " + label, anchor="rt",
                  fill=ACCENT, font=font(16))
        canvas.paste(scene.resize((592, 444), Image.Resampling.LANCZOS), (674, 48))
        draw.text((14, 506), caption, fill=INK, font=font(18))
        frame = work / f"phase-{index}.png"
        canvas.save(frame)
        inputs += ["-loop", "1", "-framerate", "15", "-i", str(frame)]
    filters = []
    background = "[1:v]"
    for index, seconds in enumerate(args.events, start=2):
        filters.append(f"{background}[{index}:v]overlay=enable='gte(t,{seconds})'[b{index}]")
        background = f"[b{index}]"
    filters += [
        "[0:v]scale=642:444,setsar=1[window]",
        f"{background}[window]overlay=14:48:shortest=1,setpts=1.5*PTS[composite]",
    ]
    video = args.output / "demo-workflow.mp4"
    subprocess.run([*inputs, "-filter_complex", ";".join(filters), "-map", "[composite]",
                    "-an", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(video)], check=True)
    # The GIF plays inline in GitHub Markdown. MP4 keeps small text sharper.
    palette = ("fps=10,split[a][b];[a]palettegen=stats_mode=diff[p];"
               "[b][p]paletteuse=dither=bayer")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video),
                    "-filter_complex", palette, "-loop", "0",
                    str(args.output / "demo-workflow.gif")], check=True)


def make_media(work, args):
    shutil.copyfile(SOURCE, work / "field-survey.apk")
    original_with_unknown_camera(work)
    env = dict(os.environ, PYTHONUTF8="1", XDG_DATA_HOME=str(work / "state"),
               LOCALAPPDATA=str(work / "state"))
    command(work, env, ["--check", "field-survey.apk"])
    command(work, env, ["field-survey.apk", "-o", "patched.apk"])
    command(work, env, ["--check", "patched.apk"])
    command(work, env, ["unknown.apk", "-o", "rejected.apk"], expected=2)
    if (work / "rejected.apk").exists():
        raise ValueError("Incompatible input unexpectedly produced an output")
    if args.android_captures:
        before, after = (Image.open(args.android_captures / f"{name}.png").convert("RGB")
                         for name in ("before", "after"))
        label = "Android emulator"
    else:
        before = screenshot(args.chromium, work, work / "field-survey.apk", "original")
        after = screenshot(args.chromium, work, work / "patched.apk", "result")
        label = "desktop Chromium"
    if before.size != after.size or before.width * 3 != before.height * 4:
        raise ValueError("Both captures must use the same 4:3 surface")
    if before.tobytes() == after.tobytes():
        raise ValueError("Camera did not change in the captures")

    # The middle half of the frame contains static opaque world objects and no HUD.
    region = (0, before.height // 4, before.width, 3 * before.height // 4)
    if ImageChops.difference(before.crop(region), after.crop(region)).getbbox():
        raise ValueError("Central world framing or screen conditions changed between captures")

    args.output.mkdir(parents=True, exist_ok=True)
    comparison(before, after, label).save(args.output / "demo-comparison.png", optimize=True)
    if args.gui_recording:
        movie(work, args, before, after, label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--chromium", help="headless Chromium executable")
    source.add_argument("--android-captures", type=Path, help="matched 4:3 emulator before.png and after.png")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/media")
    parser.add_argument("--gui-recording", type=Path, help="continuous native window MP4")
    parser.add_argument("--events", type=float, nargs=3, metavar=("APPLY", "VERIFIED", "REJECT"),
                        help="second offsets in the recording for accurate captions")
    args = parser.parse_args()
    if args.gui_recording and (not args.events or not 0 < args.events[0] < args.events[1] < args.events[2]):
        parser.error("--gui-recording requires increasing --events offsets in seconds")
    with tempfile.TemporaryDirectory(prefix="field-survey-record-") as tmp:
        make_media(Path(tmp), args)


if __name__ == "__main__":
    main()
