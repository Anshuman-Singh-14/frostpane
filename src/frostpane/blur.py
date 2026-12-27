"""A layer of blur behind a window's content, that can be faded in and out.

Windows can only blur by a fixed amount. So a blur of 30 is the fully blurred picture, drawn
30% solid over the sharp one.
"""

import ctypes
from ctypes import wintypes

from frostpane.com import ComObject, guid
from frostpane.dwm import USE_HOST_BACKDROP, set_attribute

combase = ctypes.OleDLL("combase")
messaging = ctypes.OleDLL("CoreMessaging")

# Interfaces of Windows.UI.Composition, as Windows itself lists them (Windows.UI.winmd). A number
# after a name is a function's place in that interface. The first six places are always the same.
COMPOSITOR = "b403ca50-7f8c-4e83-985f-cc45060036d8"
CREATE_SPRITE_VISUAL = 22
COMPOSITOR_3 = "c9dd8ef0-6eb1-4e3c-a658-675d9c64d4ab"
CREATE_HOST_BACKDROP_BRUSH = 6
COMPOSITOR_5 = "48ea31ad-7fcd-4076-a79c-90cc4b852c9b"
CREATE_ROUNDED_RECTANGLE = 20
COMPOSITOR_6 = "7a38b2bd-cec8-4eeb-830f-d8d07aedebc3"
CREATE_GEOMETRIC_CLIP = 7
DESKTOP_INTEROP = "29e691fa-4567-4dca-b319-d0f207eb6807"
CREATE_DESKTOP_WINDOW_TARGET = 3  # this one is classic COM, with only three fixed places
TARGET = "a1bea8ba-d726-4663-8129-6b5e7927ffa6"
PUT_ROOT = 7
VISUAL = "117e202d-a859-4c89-873b-c2aa566788e3"
PUT_CLIP, GET_OPACITY, PUT_OPACITY = 15, 22, 23
VISUAL_2 = "3052b611-56c3-4c3e-8bf3-f6e1ad473f06"
PUT_RELATIVE_SIZE = 11
SPRITE_PUT_BRUSH = 7
RECTANGLE_PUT_RADIUS, RECTANGLE_PUT_SIZE = 7, 11
BRUSH = "ab0d7608-30c0-40e9-b568-b60a6bd1fb46"
CLIP = "1ccd2a52-cfc7-4ace-9983-146bb8eb6a3c"
GEOMETRY = "e985217c-6a17-4207-abd8-5fd3dd612a9d"

SINGLE_THREADED = 0
CURRENT_THREAD = 2  # DQTYPE_THREAD_CURRENT
ALREADY_DONE = {-2147417850, -2147417842}  # RPC_E_CHANGED_MODE, RPC_E_WRONG_THREAD


class Vector2(ctypes.Structure):
    _fields_ = [("x", ctypes.c_float), ("y", ctypes.c_float)]


class QueueOptions(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("thread", ctypes.c_int), ("apartment", ctypes.c_int)]


def _prepare_thread() -> None:
    """Windows' drawing engine needs COM, and a queue on this thread for its own messages.

    The toolkit that made the window may have set these up already. That's fine too.
    """
    options = QueueOptions(ctypes.sizeof(QueueOptions), CURRENT_THREAD, 0)
    queue = ctypes.c_void_p()  # never released, because it has to live as long as the thread
    for prepare in (
        lambda: combase.RoInitialize(SINGLE_THREADED),
        lambda: messaging.CreateDispatcherQueueController(options, ctypes.byref(queue)),
    ):
        try:
            prepare()
        except OSError as problem:
            if problem.winerror not in ALREADY_DONE:
                raise


def _create_compositor() -> ComObject:
    name, text = ctypes.c_void_p(), "Windows.UI.Composition.Compositor"
    combase.WindowsCreateString(ctypes.c_wchar_p(text), len(text), ctypes.byref(name))
    made = ctypes.c_void_p()
    try:
        combase.RoActivateInstance(name, ctypes.byref(made))
    finally:
        combase.WindowsDeleteString(name)
    return ComObject(made)


class BlurLayer:
    """Create and change it on the window's own thread. Raises OSError if Windows can't."""

    def __init__(self, hwnd: int) -> None:
        if not set_attribute(hwnd, USE_HOST_BACKDROP, True):
            raise OSError("This version of Windows can't blur what is behind a window")
        _prepare_thread()
        self._compositor = _create_compositor()

        on_top = wintypes.BOOL(False)  # the window's content must stay in front
        target = self._compositor.as_interface(DESKTOP_INTEROP).make(
            CREATE_DESKTOP_WINDOW_TARGET, wintypes.HWND(hwnd), on_top
        )
        picture = self._compositor.as_interface(COMPOSITOR).make(CREATE_SPRITE_VISUAL)
        brush = self._compositor.as_interface(COMPOSITOR_3).make(CREATE_HOST_BACKDROP_BRUSH)
        picture.call(SPRITE_PUT_BRUSH, brush.as_interface(BRUSH).pointer)
        self._picture = picture.as_interface(VISUAL)
        # Always fill the window.
        self._picture.as_interface(VISUAL_2).call(PUT_RELATIVE_SIZE, Vector2(1, 1))
        self._target = target.as_interface(TARGET)
        self._target.call(PUT_ROOT, self._picture.pointer)

    @property
    def strength(self) -> int:
        opacity = ctypes.c_float()
        self._picture.call(GET_OPACITY, ctypes.pointer(opacity))
        return round(opacity.value * 100)

    @strength.setter
    def strength(self, percent: int) -> None:
        self._picture.call(PUT_OPACITY, ctypes.c_float(percent / 100))

    def round_corners(self, radius: int, width: int, height: int) -> None:
        """Cut the picture to a rounded shape. All sizes are in real pixels."""
        shape = self._compositor.as_interface(COMPOSITOR_5).make(CREATE_ROUNDED_RECTANGLE)
        shape.call(RECTANGLE_PUT_RADIUS, Vector2(radius, radius))
        shape.call(RECTANGLE_PUT_SIZE, Vector2(width, height))
        clip = self._compositor.as_interface(COMPOSITOR_6).make(
            CREATE_GEOMETRIC_CLIP, shape.as_interface(GEOMETRY).pointer
        )
        self._picture.call(PUT_CLIP, clip.as_interface(CLIP).pointer)
