import ctypes
from ctypes import wintypes

from frostpane import remove_title_bar
from frostpane.dwm import to_colorref


def height_above_content(hwnd: int) -> int:
    user32 = ctypes.WinDLL("user32")
    window, corner = wintypes.RECT(), wintypes.POINT(0, 0)
    user32.GetWindowRect(hwnd, ctypes.byref(window))
    user32.ClientToScreen(hwnd, ctypes.byref(corner))
    return corner.y - window.top


def test_the_content_reaches_the_top_of_the_window(window):
    assert height_above_content(window) > 20
    remove_title_bar(window)
    assert height_above_content(window) == 0


def test_windows_colors_are_backwards():
    assert to_colorref("#112233") == 0x332211
