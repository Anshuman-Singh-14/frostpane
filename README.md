# frostpane

Glass windows for Windows 11 apps, with blur you can adjust from 0 (clear) to 100.

```python
import tkinter
from frostpane.tkinter import Glass

root = tkinter.Tk()
root.configure(bg="#101418")  # everything with this colour turns to glass
glass = Glass(root, blur=70)
root.mainloop()
```

Windows' own Mica and Acrylic have a fixed look. Here the desktop shows sharp or blurred, or
anything in between, and you add your own colours on top.

## Pick the parts you need

| Part | For | Needs |
|---|---|---|
| `frostpane.tkinter.Glass(root, blur)` | Tkinter apps | Nothing else |
| `frostpane.remove_title_bar(hwnd)` | An app that draws its own title bar | Nothing else |
| `frostpane.pywebview.Glass(window, blur)` | [pywebview](https://pywebview.flowrl.com) apps | pywebview |
| `frostpane.ColorBehind(hwnd)` | The colour behind any of your windows | Nothing else |
| `frostpane.Glass(hwnd, blur)` | Other toolkits, see [below](#other-toolkits) | Nothing else |
| [`frostpane.css`](src/frostpane/frostpane.css) | The look of a page, in any browser | Nothing, not even Python |

## Install

```
pip install "frostpane @ git+https://github.com/Anshuman-Singh-14/frostpane@v0.2.0"
```

It needs Windows 11 and Python 3.12 or newer. For pywebview, write `frostpane[pywebview] @ ...`.

## In every part

- `glass.change(40)` changes the blur, and `glass.off()` makes an ordinary window again.
- Keep `glass` for as long as the window.
- It only works on windows that your own program made.

## Tkinter

The glass shows wherever a widget has exactly the same colour as `root`'s background, so pick a
colour that nothing else uses. Clicks on those places aren't noticed by your widgets. Call
everything on Tkinter's own thread.

## pywebview

```python
import webview
from frostpane.pywebview import Glass

window = webview.create_window("My app", "page.html")
glass = Glass(window, blur=70, title_bar=False)  # before webview.start()
webview.start()
```

`change()` and `off()` work from any thread here. With `title_bar=False` your page draws the title
bar, and `app-region: drag` in its CSS moves the window. `light`, `dark`, `light_border`
and `dark_border` set the window's solid colours, for when the glass is off.

## Your own colour

The whole look can follow one colour. Add `class="frost-color"` to `<html>` and set the colour, for
example from an `<input type="color">`:

```js
document.documentElement.style.setProperty('--frost-color', '#00b894')
```

Very light or dark colours are adjusted as far as needed, so text stays readable. `--frost-accent` and
`--frost-on-accent` are for your own buttons.

## The colour behind the window

An app can match whatever is behind it, and follow when that changes:

```python
glass.follow_background(True)  # pywebview, once the window is open. The page needs the CSS
```

It looks every 2 seconds, and the page fades to the new colour in small steps. For other toolkits,
read the colour yourself and fade to it, as in the Tkinter example:

```python
behind = frostpane.ColorBehind(hwnd)
print(behind.read())  # like "#c82828"
behind.stop()
```

- **While it's on, the window doesn't appear in screenshots or screen sharing.** Otherwise it would
  only read itself. Tell your users, and leave it off until they choose it.
- It looks at a 32 by 32 pixel copy of the screen under the window, and keeps only the average.
  Nothing is saved or sent.
- Colourful places count more than grey ones. Windows in front of yours count too.

## Other toolkits

`Glass(hwnd, blur)` takes the handle of the outer window. Call it on the thread that made the window.
`glass.round_corners(radius, width, height)` is for a window that draws its own rounded shape.

The content has to be in a child window with a drawing surface of its own, as a web view has.
Windows draws the blur **over** anything the outer window paints itself, so a toolkit that does that
needs its own small part, like the one for Tkinter. PySide and PyQt haven't been tried.

## The CSS

Copy the file, or read it from `frostpane.CSS`. Put `class="frost"` on `<html>` and
`class="frost-pane"` on each card. Then set your own colours:

```css
:root {
  --frost-accent: #b26bff;
  --frost-transparency: 20%;
}
```

On an ordinary website the cards blur what is behind them on the page. Only a desktop app can show
the desktop. In an Electron app, use its own `backgroundMaterial` for the window, and this CSS for
the page.

## Examples

```
python examples/tkinter_window.py
python examples/web_window.py
```

## How it works

1. Windows' desktop manager (DWM) is told to let the see-through parts of the window show through.
2. A layer with Windows' own blurred picture of the desktop goes behind the content. Windows can
   only blur by a fixed amount, so a blur of 30 is that picture drawn 30% solid over the sharp one.
3. The app or the CSS adds colour on top.

If Windows can't blur, the glass stays clear and the reason is logged. The blur
also follows **Transparency effects** in Windows' settings, and the PC's power settings.

## Tests

```
python -m pip install -e ".[dev]"
python -m pytest
```

MIT licence.
