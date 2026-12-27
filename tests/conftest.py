import ctypes

import pytest


@pytest.fixture
def make_window():
    """Plain Windows windows, never shown and made without any toolkit."""
    user32 = ctypes.WinDLL("user32")
    made = []

    def make() -> int:
        made.append(user32.CreateWindowExW(0, "STATIC", "", 0x00CF0000, 0, 0, 300, 200, 0, 0, 0, 0))
        return made[-1]

    yield make
    for hwnd in made:
        user32.DestroyWindow(hwnd)


@pytest.fixture
def window(make_window) -> int:
    return make_window()
