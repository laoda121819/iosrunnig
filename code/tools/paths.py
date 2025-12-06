"""
paths.py
helper utilities for locating files both in source and frozen (PyInstaller) builds
"""
from pathlib import Path
import sys


def get_base_dir() -> Path:
    """
    Return the directory that contains project assets.
    When frozen by PyInstaller, sys._MEIPASS points to the temp unpack dir.
    """
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    # code/tools/paths.py -> parents[2] == project root
    return Path(__file__).resolve().parents[2]


BASE_DIR = get_base_dir()
