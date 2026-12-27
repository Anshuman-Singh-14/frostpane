"""The glass itself. It only needs a window's handle, not a certain toolkit."""

import logging

from frostpane import dwm
from frostpane.blur import BlurLayer

log = logging.getLogger(__name__)


class Glass:
    """Makes a window see-through, with blur from 0 (clear) to 100.

    Use it on the thread that made the window. The window's content has to be in a child window
    with a drawing surface of its own, such as a web view, and the desktop shows wherever that
    is see-through. Windows draws the blur over anything the outer window paints itself.
    """

    def __init__(self, hwnd: int, blur: int = 70) -> None:
        self._hwnd = hwnd
        self._layer: BlurLayer | None = None  # made the first time it's needed
        self._corners: tuple[int, int, int] | None = None
        self.change(blur)

    def change(self, blur: int) -> None:
        """Also turns the glass on again after off()."""
        if not 0 <= blur <= 100:
            raise ValueError("blur must be from 0 to 100")
        # Windows paints the border colour behind the whole window, which would block the glass.
        dwm.set_attribute(self._hwnd, dwm.BORDER_COLOR, dwm.NO_COLOR)
        dwm.set_attribute(self._hwnd, dwm.BACKDROP, dwm.SOLID)
        dwm.set_clear(self._hwnd, True)
        self._set_blur(blur)

    def off(self) -> None:
        """An ordinary window again. Give its content a solid colour yourself."""
        self._set_blur(0)
        dwm.set_clear(self._hwnd, False)
        dwm.set_attribute(self._hwnd, dwm.BORDER_COLOR, dwm.DEFAULT_COLOR)

    def round_corners(self, radius: int, width: int, height: int) -> None:
        """Cut the blur to a rounded shape, for a window that draws its own. In real pixels,
        so call it again when the window's size changes."""
        self._corners = (radius, width, height)
        if self._layer:
            self._layer.round_corners(*self._corners)

    def _set_blur(self, percent: int) -> None:
        try:
            if self._layer is None and percent > 0:
                self._layer = BlurLayer(self._hwnd)
                if self._corners:
                    self._layer.round_corners(*self._corners)
            if self._layer:
                self._layer.strength = percent
        except OSError:  # the glass just stays clear
            log.exception("Could not blur what is behind the window")
