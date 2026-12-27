"""Finds the average colour behind a window, so that an app can match it.

Windows draws the blurred background without letting apps read it. So this looks at the screen,
but only at a tiny copy of the part under the window, and only the average is kept.
"""

import ctypes
from ctypes import wintypes

from frostpane.dwm import gdi32
from frostpane.frame import user32

for function in (
    user32.GetDC, gdi32.CreateCompatibleDC, gdi32.CreateCompatibleBitmap, gdi32.SelectObject,
):  # fmt: skip
    function.restype = ctypes.c_void_p

# For SetWindowDisplayAffinity. While hidden from captures, a window doesn't read itself.
VISIBLE_TO_CAPTURES, HIDDEN_FROM_CAPTURES = 0, 0x11
SIZE = 32  # the copy has 32 by 32 pixels
SRCCOPY = 0x00CC0020
SMALLEST_CHANGE = 12  # smaller ones aren't worth redrawing a window for

Color = tuple[int, int, int]  # red, green and blue, from 0 to 255


class BitmapInfo(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG),
                ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("others", wintypes.DWORD * 6)]  # fmt: skip


def read_pixels(area: wintypes.RECT) -> bytes:
    """A tiny copy of this part of the screen: blue, green, red and an unused byte per pixel."""
    screen = ctypes.c_void_p(user32.GetDC(None))
    memory = ctypes.c_void_p(gdi32.CreateCompatibleDC(screen))
    bitmap = ctypes.c_void_p(gdi32.CreateCompatibleBitmap(screen, SIZE, SIZE))
    before = ctypes.c_void_p(gdi32.SelectObject(memory, bitmap))
    pixels = ctypes.create_string_buffer(SIZE * SIZE * 4)
    info = BitmapInfo(ctypes.sizeof(BitmapInfo), SIZE, SIZE, 1, 32)
    try:
        width, height = area.right - area.left, area.bottom - area.top
        gdi32.StretchBlt(
            memory, 0, 0, SIZE, SIZE, screen, area.left, area.top, width, height, SRCCOPY
        )
        gdi32.SelectObject(memory, before)
        gdi32.GetDIBits(memory, bitmap, 0, SIZE, pixels, ctypes.byref(info), 0)
    finally:
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(None, screen)
    return pixels.raw


def average(pixels: bytes) -> Color:
    """Colourful pixels count more than grey ones, because most of a screen is grey text and
    white pages."""
    total, sums = 0, [0, 0, 0]
    for blue, green, red in zip(pixels[0::4], pixels[1::4], pixels[2::4]):
        weight = 4 + max(red, green, blue) - min(red, green, blue)
        total += weight
        for i, part in enumerate((red, green, blue)):
            sums[i] += weight * part
    return tuple(round(part / total) for part in sums)


class ColorBehind:
    """Reads the colour behind a window that your own program made.

    From now until stop(), the window doesn't appear in screenshots or screen sharing. Without
    that it would only read itself. Raises OSError if Windows can't do it.
    """

    def __init__(self, hwnd: int) -> None:
        self._hwnd = wintypes.HWND(hwnd)
        self._last: Color | None = None
        if not user32.SetWindowDisplayAffinity(self._hwnd, HIDDEN_FROM_CAPTURES):
            raise OSError("Windows can't hide this window from captures")

    def read(self) -> str | None:
        """Like "#112233". None until the window has been visible.

        It takes a few milliseconds. Every 2 seconds is often enough, with a slow fade between
        the colours. A hidden or minimized window keeps its last colour.
        """
        if user32.IsWindowVisible(self._hwnd) and not user32.IsIconic(self._hwnd):
            area = wintypes.RECT()
            user32.GetWindowRect(self._hwnd, ctypes.byref(area))
            now = average(read_pixels(area))
            change = sum(abs(a - b) for a, b in zip(now, self._last or ()))
            if self._last is None or change >= SMALLEST_CHANGE:
                self._last = now
        return None if self._last is None else "#" + bytes(self._last).hex()

    def stop(self) -> None:
        """The window appears in screenshots and screen sharing again."""
        user32.SetWindowDisplayAffinity(self._hwnd, VISIBLE_TO_CAPTURES)
