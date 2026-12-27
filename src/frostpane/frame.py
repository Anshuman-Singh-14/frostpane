"""Removes the Windows title bar but keeps a normal window: borders, shadow, snapping.

Your app draws its own title bar and buttons, so that the glass covers the whole window.
"""

import ctypes
from ctypes import wintypes

from frostpane.dwm import CAPTION_COLOR, NO_COLOR, set_attribute

user32 = ctypes.WinDLL("user32")
comctl32 = ctypes.WinDLL("comctl32")

WM_NCCALCSIZE = 0x0083
GWL_STYLE = -16
WS_SYSMENU = 0x00080000
SM_CYSIZEFRAME, SM_CXPADDEDBORDER = 33, 92
SWP_NOSIZE_NOMOVE_NOZORDER_NOACTIVATE_FRAMECHANGED = 0x0037

MessageHandler = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t,
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
    ctypes.c_size_t, ctypes.c_size_t,
)  # fmt: skip
comctl32.DefSubclassProc.argtypes = MessageHandler._argtypes_[:4]
comctl32.DefSubclassProc.restype = ctypes.c_ssize_t
comctl32.SetWindowSubclass.argtypes = [
    wintypes.HWND, MessageHandler, ctypes.c_size_t, ctypes.c_size_t,
]  # fmt: skip
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]


@MessageHandler
def _on_message(hwnd, message, wparam, lparam, _id, _data):
    """Windows asks how much of the window is border. We answer: none at the top."""
    if message != WM_NCCALCSIZE or not wparam:
        return comctl32.DefSubclassProc(hwnd, message, wparam, lparam)
    area = wintypes.RECT.from_address(lparam)
    top = area.top
    result = comctl32.DefSubclassProc(hwnd, message, wparam, lparam)
    area.top = top
    if user32.IsZoomed(hwnd):
        # A maximized window hangs over the screen edge by the width of its border.
        dpi = user32.GetDpiForWindow(hwnd)
        for part in (SM_CYSIZEFRAME, SM_CXPADDEDBORDER):
            area.top += user32.GetSystemMetricsForDpi(part, dpi)
    return result


def remove_title_bar(hwnd: int) -> None:
    """Call it on the thread that made the window."""
    comctl32.SetWindowSubclass(hwnd, _on_message, 1, 0)
    # Without this, Windows' own buttons would show through the glass.
    style = user32.GetWindowLongPtrW(hwnd, GWL_STYLE)
    user32.SetWindowLongPtrW(hwnd, GWL_STYLE, style & ~WS_SYSMENU)
    # With "Show accent colour on title bars" on, Windows would paint a strip behind the glass.
    set_attribute(hwnd, CAPTION_COLOR, NO_COLOR)
    user32.SetWindowPos(
        wintypes.HWND(hwnd), None, 0, 0, 0, 0, SWP_NOSIZE_NOMOVE_NOZORDER_NOACTIVATE_FRAMECHANGED
    )
