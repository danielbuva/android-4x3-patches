#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("Android 4:3 Patches requires Python 3.11 or newer. "
             "Install a supported interpreter from https://www.python.org/downloads/.")

if sys.version_info < (3, 11):
    sys.exit("Android 4:3 Patches requires Python 3.11 or newer. Install Python from https://www.python.org/downloads/")

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from android4x3.cli import main  # noqa: E402


if __name__ == "__main__":
    main()
