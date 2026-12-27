"""Looks at what is really drawn. The blur is swapped for red, because the blur itself depends
on what is behind the window. The window is outside the screen."""

import ctypes
import time
import tkinter
from ctypes import wintypes

import pytest

from frostpane import blur
from frostpane.tkinter import Glass

user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
for function in (user32.GetWindowDC, gdi32.CreateCompatibleDC, gdi32.CreateCompatibleBitmap):
    function.restype = ctypes.c_void_p
CREATE_COLOR_BRUSH, SPRITE = 8, "08e05581-1ad1-4f97-9757-402d76e4233b"
RED, GREEN, BLUE = (255, 0, 0), (0, 255, 0), (0, 0, 255)


class Color(ctypes.Structure):
    _fields_ = [(part, ctypes.c_ubyte) for part in "argb"]


def make_red(layer: blur.BlurLayer) -> None:
    compositor = layer._compositor.as_interface(blur.COMPOSITOR)
    brush = compositor.make(CREATE_COLOR_BRUSH, Color(255, *RED)).as_interface(blur.BRUSH)
    layer._picture.as_interface(SPRITE).call(blur.SPRITE_PUT_BRUSH, brush.pointer)


def colors(hwnd: int, *places: tuple[float, float]) -> list[tuple[int, int, int]]:
    """Copies only this window, never the screen. Places go from 0 to 1."""
    area, window = wintypes.RECT(), wintypes.HWND(hwnd)
    user32.GetWindowRect(window, ctypes.byref(area))
    width, height = area.right - area.left, area.bottom - area.top
    screen = ctypes.c_void_p(user32.GetWindowDC(window))
    memory = ctypes.c_void_p(gdi32.CreateCompatibleDC(screen))
    bitmap = ctypes.c_void_p(gdi32.CreateCompatibleBitmap(screen, width, height))
    gdi32.SelectObject(memory, bitmap)
    user32.PrintWindow(window, memory, 2)  # 2: with the layers that Windows adds
    found = [gdi32.GetPixel(memory, int(width * x), int(height * y)) for x, y in places]
    gdi32.DeleteDC(memory)
    gdi32.DeleteObject(bitmap)
    user32.ReleaseDC(window, screen)
    return [tuple(number.to_bytes(4, "little", signed=True)[:3]) for number in found]


@pytest.fixture
def root():
    root = tkinter.Tk()
    root.geometry("300x200-5000+100")
    root.configure(bg="#0000ff")
    tkinter.Label(root, text=" ", bg="#00ff00", font=("Segoe UI", 20)).pack(fill="x")
    tkinter.Label(root, bg="#0000ff").pack(fill="both", expand=True)
    yield root
    root.destroy()


def wait(root: tkinter.Tk, seconds: float = 0.5) -> None:
    end = time.time() + seconds
    while time.time() < end:
        root.update()
        time.sleep(0.01)


def test_tkinter_shows_the_blur_behind_its_content(root):
    label, empty = (0.5, 0.25), (0.5, 0.8)
    wait(root)
    hwnd = int(root.wm_frame(), 16)
    if colors(hwnd, label, empty) != [GREEN, BLUE]:
        pytest.skip("Windows isn't drawing windows here")

    pane = Glass(root, blur=100)
    make_red(pane._layer)
    wait(root)
    assert colors(hwnd, label, empty) == [GREEN, RED]

    pane.off()
    wait(root)
    assert colors(hwnd, label, empty) == [GREEN, BLUE]

    pane.change(100)
    wait(root)
    assert colors(hwnd, label, empty) == [GREEN, RED]
