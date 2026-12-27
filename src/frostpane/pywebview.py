"""Glass for a pywebview window (Microsoft Edge WebView2 inside a .NET form)."""

import logging
from ctypes import wintypes
from threading import Event, Thread

import webview

from frostpane import dwm, glass
from frostpane.behind import ColorBehind
from frostpane.frame import remove_title_bar, user32

log = logging.getLogger(__name__)

SWP_NOMOVE_NOZORDER_NOACTIVATE = 0x0016
SECONDS = 2  # between two readings. As long as the fade in frostpane.css

# Used by frostpane.css, for as long as the page has this class.
SHOW_COLOR = """{ const root = document.documentElement
root.style.setProperty('--frost-behind', '%s'); root.classList.add('frost-live') }"""
FORGET_COLOR = "document.documentElement.classList.remove('frost-live')"


class Glass:
    """Make it before webview.start(). change() and off() work from any thread.

    `light` and `dark` are the window's solid colours, for when the glass is off. The
    border then has Windows' own colour, unless you choose one.
    With title_bar=False the page draws its own, and `app-region: drag` in its CSS moves
    the window. That needs a page loaded from a url, not from html text.
    """

    def __init__(
        self,
        window: webview.Window,
        blur: int = 70,
        on: bool = True,
        title_bar: bool = True,
        light: str = "#f3f3f3",
        dark: str = "#202020",
        light_border: str | None = None,
        dark_border: str | None = None,
    ) -> None:
        self._window = window
        self._blur, self._on, self._title_bar = blur, on, title_bar
        self._light, self._dark = (light, light_border), (dark, dark_border)
        self._glass: glass.Glass | None = None
        self._behind: ColorBehind | None = None  # only while following the background
        self._stop = Event()
        window.events.before_show += self._start

    def change(self, blur: int) -> None:
        self._blur, self._on = blur, True
        self._repaint()

    def off(self) -> None:
        self.follow_background(False)
        self._on = False
        self._repaint()

    def follow_background(self, on: bool) -> None:
        """Give the page the average colour of what is behind the window, and keep it up to date.

        Call it once the window is open. The page needs frostpane.css. While this is on, the
        window doesn't appear in screenshots or screen sharing.
        """
        if on == (self._behind is not None):
            return
        if on:
            self._behind = ColorBehind(self._window.native.Handle.ToInt64())
            self._stop = Event()
            Thread(target=self._follow, args=(self._behind, self._stop), daemon=True).start()
        else:
            behind, self._behind = self._behind, None  # before the thread wakes up and looks
            behind.stop()
            self._stop.set()

    def _follow(self, behind: ColorBehind, stop: Event) -> None:
        try:
            while not stop.is_set():
                if color := behind.read():
                    self._window.run_js(SHOW_COLOR % color)  # each time, for a page that reloaded
                stop.wait(SECONDS)
            # Unless the window has closed, or it was switched on again already.
            if self._behind is None and not self._window.events.closed.is_set():
                self._window.run_js(FORGET_COLOR)
        except Exception:  # such as a window that closed at this moment
            log.debug("Stopped following the background", exc_info=True)

    def _start(self) -> None:
        from Microsoft.Win32 import SystemEvents  # .NET, only available once pywebview has started

        form = self._window.native
        if not self._title_bar:
            remove_title_bar(form.Handle.ToInt64())
            _keep_size_when_restored(form)
            form.webview.CoreWebView2InitializationCompleted += self._allow_dragging
        self._paint()

        def on_preference(sender, event) -> None:  # the user may have changed light or dark mode
            self._repaint()

        def on_closed(sender, event) -> None:
            SystemEvents.UserPreferenceChanged -= on_preference
            self._glass = None
            self.follow_background(False)

        SystemEvents.UserPreferenceChanged += on_preference
        form.FormClosed += on_closed

    def _allow_dragging(self, sender, event) -> None:
        """This only applies from the next load, so load the page again."""
        sender.CoreWebView2.Settings.IsNonClientRegionSupportEnabled = True
        if self._window.real_url:
            sender.CoreWebView2.Navigate(self._window.real_url)

    def _repaint(self) -> None:
        """Only the thread that made a window may change it. Invoke runs this on that thread."""
        form = self._window.native
        if form is None or not form.IsHandleCreated:
            return  # _start() will use the new values
        from System import Func, Type

        form.Invoke(Func[Type](self._paint))

    def _paint(self) -> None:
        from System.Drawing import Color, ColorTranslator

        form = self._window.native
        if self._on:
            if self._glass is None:
                self._glass = glass.Glass(form.Handle.ToInt64(), self._blur)
            else:
                self._glass.change(self._blur)
            form.BackColor = Color.Black  # Windows treats black here as see-through
            form.webview.DefaultBackgroundColor = Color.Transparent
        else:
            if self._glass:
                self._glass.off()
            color, border = self._dark if form.is_dark_theme() else self._light
            hwnd = form.Handle.ToInt64()
            number = dwm.to_colorref(border) if border else dwm.DEFAULT_COLOR
            dwm.set_attribute(hwnd, dwm.BORDER_COLOR, number)
            if not self._title_bar:  # pywebview turns on Mica in dark mode, for the title bar
                dwm.set_attribute(hwnd, dwm.BACKDROP, dwm.SOLID)
            form.BackColor = ColorTranslator.FromHtml(color)
            form.webview.DefaultBackgroundColor = form.BackColor


def _keep_size_when_restored(form) -> None:
    """.NET still makes room for a title bar when a window is restored, so it would grow
    a little every time. Put back the size it had before."""
    from System import Action
    from System.Windows.Forms import FormWindowState

    hwnd = wintypes.HWND(form.Handle.ToInt64())
    normal_size = (form.Width, form.Height)
    was_normal, restoring = True, False

    def finish_restore() -> None:
        nonlocal restoring
        # Snapped to half the screen? Then Windows has already chosen the size.
        if form.WindowState == FormWindowState.Normal and not user32.IsWindowArranged(hwnd):
            user32.SetWindowPos(hwnd, None, 0, 0, *normal_size, SWP_NOMOVE_NOZORDER_NOACTIVATE)
        restoring = False

    def on_resize(sender, event) -> None:
        nonlocal normal_size, was_normal, restoring
        is_normal = form.WindowState == FormWindowState.Normal
        if is_normal and not was_normal:
            restoring = True
            form.BeginInvoke(Action(finish_restore))  # after .NET has set its own size
        elif is_normal and not restoring and not user32.IsWindowArranged(hwnd):
            normal_size = (form.Width, form.Height)
        was_normal = is_normal

    form.Resize += on_resize
