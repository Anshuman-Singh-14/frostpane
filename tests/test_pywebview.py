import time
from unittest.mock import MagicMock

import pytest

from frostpane import behind
from frostpane.pywebview import FORGET_COLOR, SHOW_COLOR, Glass

RED = SHOW_COLOR % "#ff0000"


@pytest.fixture
def page(window, monkeypatch):
    """A stand-in for a pywebview window. Remembers the scripts that its page was given."""
    monkeypatch.setattr(behind, "read_pixels", lambda area: b"\x00\x00\xff\x00")
    monkeypatch.setattr(behind.user32, "IsWindowVisible", lambda hwnd: True)
    page = MagicMock()
    page.scripts = []
    page.native.Handle.ToInt64.return_value = window
    page.events.closed.is_set.return_value = False
    page.run_js.side_effect = page.scripts.append
    return page


def wait_for(page, scripts):
    end = time.time() + 2
    while page.scripts != scripts and time.time() < end:
        time.sleep(0.01)
    assert page.scripts == scripts


def test_the_page_gets_the_color_until_it_is_switched_off(page):
    pane = Glass(page)
    pane.follow_background(True)
    pane.follow_background(True)  # already on
    wait_for(page, [RED])
    pane.follow_background(False)
    wait_for(page, [RED, FORGET_COLOR])


def test_off_and_on_again_quickly_keeps_following(page):
    pane = Glass(page)
    pane.follow_background(True)
    wait_for(page, [RED])
    pane.follow_background(False)
    pane.follow_background(True)
    time.sleep(0.2)
    assert page.scripts[-1] == RED
    pane.follow_background(False)
