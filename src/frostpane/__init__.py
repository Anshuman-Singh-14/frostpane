"""Glass windows for Windows 11. For windows that your own program made."""

import sys
from pathlib import Path

if sys.platform != "win32":
    raise ImportError("frostpane only works on Windows")

from frostpane.behind import ColorBehind
from frostpane.frame import remove_title_bar
from frostpane.glass import Glass

CSS = Path(__file__).with_name("frostpane.css")  # the matching look for web pages

__all__ = ["CSS", "ColorBehind", "Glass", "remove_title_bar"]
