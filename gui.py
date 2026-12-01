"""Launch the local desktop utility from a source checkout or release archive."""

import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("Android 4:3 Patches requires Python 3.11 or newer. "
             "Install a supported interpreter from https://www.python.org/downloads/.")

if sys.version_info < (3, 11):  # noqa: UP036 - also launched by older system interpreters
    sys.exit(
        "Android 4:3 Patches requires Python 3.11 or newer. See https://www.python.org/downloads/"
    )

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from android4x3.gui import main

if __name__ == "__main__":
    main()
