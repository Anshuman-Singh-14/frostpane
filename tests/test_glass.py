import subprocess
import sys
import threading

import pytest

from frostpane import CSS, Glass, glass
from frostpane.blur import BlurLayer


def test_the_blur_follows_change(window):
    pane = Glass(window, blur=30)
    assert pane._layer.strength == 30
    pane.change(100)
    assert pane._layer.strength == 100
    pane.off()
    assert pane._layer.strength == 0


def test_clear_glass_needs_no_blur_layer(window):
    assert Glass(window, blur=0)._layer is None


@pytest.mark.parametrize("blur", [-1, 101])
def test_a_wrong_blur_is_refused(window, blur):
    with pytest.raises(ValueError):
        Glass(window, blur)


def test_a_window_that_does_not_exist_is_refused():
    with pytest.raises(OSError):
        Glass(0)


def test_two_windows_on_one_thread_can_have_rounded_glass(make_window):
    for pane in [Glass(make_window()), Glass(make_window())]:
        pane.round_corners(50, 600, 255)
        assert pane._layer.strength == 70


def test_corners_set_before_the_blur_are_kept(window, monkeypatch):
    cut = []
    monkeypatch.setattr(BlurLayer, "round_corners", lambda self, *shape: cut.append(shape))
    pane = Glass(window, blur=0)
    pane.round_corners(9, 80, 40)
    pane.change(50)
    assert cut == [(9, 80, 40)]


def test_the_glass_stays_clear_when_windows_cannot_blur(window, monkeypatch, caplog):
    def fail(hwnd):
        raise OSError("no blur")

    monkeypatch.setattr(glass, "BlurLayer", fail)
    Glass(window)
    assert "Could not blur" in caplog.text


def test_many_windows_can_come_and_go(make_window):
    for _ in range(50):
        Glass(make_window())


def test_it_works_on_a_new_thread(make_window):
    results = []

    def work():
        results.append(Glass(make_window(), 40)._layer.strength)

    thread = threading.Thread(target=work)
    thread.start()
    thread.join()
    assert results == [40]


def test_the_core_loads_no_toolkit():
    code = "import sys, frostpane; print([m for m in ('webview', 'clr', 'tkinter') if m in sys.modules])"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.stdout.strip() == "[]"


def test_the_css_comes_with_the_package():
    assert ".frost-pane" in CSS.read_text(encoding="utf8")
