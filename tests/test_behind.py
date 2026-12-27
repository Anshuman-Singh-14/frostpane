"""None of these tests look at the real screen."""

import ctypes
from ctypes import wintypes

import pytest

from frostpane import ColorBehind, behind
from frostpane.behind import HIDDEN_FROM_CAPTURES, VISIBLE_TO_CAPTURES, average

RED, GREY = b"\x00\x00\xff\x00", b"\x80\x80\x80\x00"  # blue, green, red, unused


@pytest.fixture
def screen(monkeypatch):
    seen = {"pixels": RED, "visible": True}
    monkeypatch.setattr(behind, "read_pixels", lambda area: seen["pixels"])
    monkeypatch.setattr(behind.user32, "IsWindowVisible", lambda hwnd: seen["visible"])
    return seen


def affinity(hwnd: int) -> int:
    value = wintypes.DWORD()
    ctypes.windll.user32.GetWindowDisplayAffinity(hwnd, ctypes.byref(value))
    return value.value


def test_colorful_pixels_count_more_than_grey_ones():
    red, green, blue = average(RED + GREY * 9)
    assert red > 220 and green == blue < 30
    assert average(GREY) == (128, 128, 128)


def test_the_window_is_hidden_from_captures_until_stop(window, screen):
    color = ColorBehind(window)
    assert (color.read(), affinity(window)) == ("#ff0000", HIDDEN_FROM_CAPTURES)
    color.stop()
    assert affinity(window) == VISIBLE_TO_CAPTURES


def test_small_changes_are_ignored(window, screen):
    color = ColorBehind(window)
    color.read()
    screen["pixels"] = b"\x02\x02\xff\x00"
    assert color.read() == "#ff0000"
    screen["pixels"] = GREY
    assert color.read() == "#808080"


def test_a_hidden_window_keeps_its_last_color(window, screen):
    screen["visible"] = False
    color = ColorBehind(window)
    assert color.read() is None
    screen["visible"] = True
    color.read()
    screen.update(pixels=GREY, visible=False)
    assert color.read() == "#ff0000"


def test_a_window_that_does_not_exist_is_refused():
    with pytest.raises(OSError):
        ColorBehind(1)
