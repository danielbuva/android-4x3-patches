"""Build the original Field Survey fixture using the official SDK and a JDK."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SDK_VERSION = "36.0.0"
sys.path.insert(0, str(HERE.parent / "src"))

from android4x3.errors import PatchError
from android4x3.output import publish_apk


def sdk_root():
    roots = [
        os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"),
        Path.home() / "Library/Android/sdk", Path.home() / "Android/Sdk",
        Path.home() / "AppData/Local/Android/Sdk",
        Path("/opt/homebrew/share/android-commandlinetools"),
        Path("/usr/local/share/android-commandlinetools"),
    ]
    for root in roots:
        if root and (Path(root) / "build-tools" / SDK_VERSION).is_dir() and (
            Path(root) / "platforms/android-36/android.jar"
        ).is_file():
            return Path(root).resolve()
    raise ValueError('Set ANDROID_HOME to an SDK with "platforms;android-36" and "build-tools;36.0.0".')


def build(output):
    sdk = sdk_root()
    tools = sdk / "build-tools" / SDK_VERSION
    android = sdk / "platforms/android-36/android.jar"
    java, javac = shutil.which("java"), shutil.which("javac")
    if not (java and javac):
        raise ValueError("Install a JDK with java and javac on PATH.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".field-survey-", dir=output.parent) as tmp:
        work = Path(tmp)
        # Relative arguments work with older Java launchers on Windows Unicode paths.
        shutil.copyfile(HERE / "AndroidManifest.xml", work / "AndroidManifest.xml")
        shutil.copyfile(HERE / "src/SurveyActivity.java", work / "SurveyActivity.java")
        commands = [
            [str(tools / ("aapt2.exe" if os.name == "nt" else "aapt2")), "link",
             "-I", str(android), "--manifest", "AndroidManifest.xml", "-o", "resources.apk"],
            [javac, "--release", "8", "-g:none", "-classpath", str(android),
             "-d", ".", "SurveyActivity.java"],
            [java, "-cp", str(tools / "lib/d8.jar"), "com.android.tools.r8.D8",
             "--release", "--min-api", "26", "--lib", str(android), "--output", ".",
             "org/android4x3/fieldsurvey/SurveyActivity.class"],
        ]
        for command in commands:
            subprocess.run(command, cwd=work, check=True)
        with zipfile.ZipFile(work / "resources.apk") as package:
            members = {name: package.read(name) for name in package.namelist()}
        members["classes.dex"] = (work / "classes.dex").read_bytes()
        for name in ("scene.html", "viewport.css"):
            members["assets/" + name] = (HERE / "assets" / name).read_bytes()
        with zipfile.ZipFile(work / "field-survey.apk", "w") as apk:
            for name, data in sorted(members.items()):
                info = zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                apk.writestr(info, data)
        publish_apk(work / "field-survey.apk", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("output/field-survey.apk"))
    args = parser.parse_args()
    try:
        build(args.output.resolve())
    except (ValueError, OSError, PatchError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
    print(args.output)
