"""The program's entry point (PyInstaller builds EngineExtManager.exe from it)."""
import sys

from modder_tool.__main__ import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
