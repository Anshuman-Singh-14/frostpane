"""Settings of a window that Windows' desktop manager (DWM) draws."""

import ctypes
from ctypes import wintypes

dwmapi = ctypes.OleDLL("dwmapi")
gdi32 = ctypes.WinDLL("gdi32")
gdi32.CreateRectRgn.restype = wintypes.HRGN
gdi32.DeleteObject.argtypes = [wintypes.HRGN]

# Microsoft's docs list these numbers under DWMWINDOWATTRIBUTE.
USE_HOST_BACKDROP = 17  # lets a window use the blurred picture of what is behind it
BORDER_COLOR, CAPTION_COLOR, BACKDROP = 34, 35, 38
NO_COLOR, DEFAULT_COLOR = 0xFFFFFFFE, 0xFFFFFFFF
SOLID = 1  # DWMSBT_NONE: none of Windows' own materials

ENABLE, REGION = 1, 2  # for DwmEnableBlurBehindWindow


class BlurBehind(ctypes.Structure):
    _fields_ = [("flags", wintypes.DWORD), ("enable", wintypes.BOOL),
                ("region", wintypes.HRGN), ("maximized", wintypes.BOOL)]  # fmt: skip


def set_attribute(hwnd: int, attribute: int, value: int) -> bool:
    """False if this version of Windows doesn't know the attribute."""
    number = wintypes.DWORD(value)
    try:
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd), attribute, ctypes.byref(number), ctypes.sizeof(number)
        )
    except OSError:
        return False
    return True


def set_clear(hwnd: int, on: bool) -> None:
    """Let the see-through parts of a window show what is behind it.

    The Windows function has "blur" in its name, but since Windows 8 it doesn't blur. The
    region is empty because there is nothing to blur.
    """
    region = gdi32.CreateRectRgn(0, 0, -1, -1) if on else None
    change = BlurBehind(ENABLE | REGION if on else ENABLE, on, region, False)
    try:
        dwmapi.DwmEnableBlurBehindWindow(wintypes.HWND(hwnd), ctypes.byref(change))
    finally:
        if region:
            gdi32.DeleteObject(region)


def to_colorref(color: str) -> int:
    """Windows stores colours backwards: "#112233" becomes 0x332211."""
    return int.from_bytes(bytes.fromhex(color[1:]), "little")
