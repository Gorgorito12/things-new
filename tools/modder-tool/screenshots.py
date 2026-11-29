"""Drives the window from code (no mouse) and saves PNGs: modder_tool/drive.py, from the source code.

    python -I tools/modder-tool/screenshots.py <out folder> <steps.txt> [--journal DIR] [--packs DIR] [--scale S]

The steps are listed in modder_tool/drive.py. The built program does the same with --drive <steps.txt> <out>.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from modder_tool import drive  # noqa: E402

if __name__ == "__main__":
    out, steps = sys.argv[1], sys.argv[2]
    sys.exit(drive.main([steps, out] + sys.argv[3:]))
