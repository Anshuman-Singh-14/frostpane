"""Glass for a Tkinter window."""

from ctypes import wintypes

from frostpane import glass
from frostpane.frame import user32

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x80000  # gives a window its own drawing surface
LWA_COLORKEY = 1
REDRAW_ALL = 0x85  # RDW_INVALIDATE, RDW_ERASE and RDW_ALLCHILDREN

user32.SetLayeredWindowAttributes.argtypes = [
    wintypes.HWND, wintypes.DWORD, wintypes.BYTE, wintypes.DWORD,
]  # fmt: skip


class Glass(glass.Glass):
    """The glass shows wherever the window has exactly the colour of root's background.

    Tkinter's content is normally drawn on the outer window's surface, and Windows can't put
    the blur behind that. So the content gets a surface of its own, without that one colour.
    """

    def __init__(self, root, blur: int = 70) -> None:
        root.update()  # the handles only exist once the window does
        self._content = root.winfo_id()
        red, green, blue = (part >> 8 for part in root.winfo_rgb(root.cget("background")))
        self._see_through = red | green << 8 | blue << 16
        super().__init__(int(root.wm_frame(), 16), blur)

    def change(self, blur: int) -> None:
        super().change(blur)
        self._set_layered(True)
        user32.SetLayeredWindowAttributes(self._content, self._see_through, 0, LWA_COLORKEY)

    def off(self) -> None:
        """An ordinary window again, with root's background colour."""
        self._set_layered(False)
        super().off()

    def _set_layered(self, on: bool) -> None:
        style = user32.GetWindowLongPtrW(self._content, GWL_EXSTYLE)
        style = style | WS_EX_LAYERED if on else style & ~WS_EX_LAYERED
        user32.SetWindowLongPtrW(self._content, GWL_EXSTYLE, style)
        # Draw it again, or it stays empty until something in it changes.
        user32.RedrawWindow(wintypes.HWND(self._content), None, None, REDRAW_ALL)
