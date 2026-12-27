"""Glass on a pywebview window, with its own title bar."""

from pathlib import Path

import webview

import frostpane
from frostpane.pywebview import Glass

window = webview.create_window(
    "frostpane", str(Path(__file__).with_name("page.html")), width=640, height=560
)
glass = Glass(window, blur=70, title_bar=False)


def change(on: bool, blur: int, match: bool) -> None:
    if on:
        glass.change(blur)
        glass.follow_background(match)
    else:
        glass.off()


def close() -> None:
    window.destroy()


window.expose(change, close)
window.events.loaded += lambda: window.load_css(frostpane.CSS.read_text(encoding="utf8"))
webview.start()
