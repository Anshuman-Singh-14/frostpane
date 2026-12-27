"""Glass on a Tkinter window, with text in the colour of what is behind it."""

import tkinter
from tkinter import ttk

from frostpane import ColorBehind
from frostpane.tkinter import Glass

SEE_THROUGH = "#101418"  # everything with exactly this colour turns to glass

root = tkinter.Tk()
root.title("frostpane: Tkinter")
root.geometry("480x240")
root.configure(bg=SEE_THROUGH)
ttk.Style().configure("TScale", background=SEE_THROUGH)

glass = Glass(root, blur=70)

label = tkinter.Label(root, text="Blur: 70", bg=SEE_THROUGH, fg="white", font=("Segoe UI", 14))
label.pack(pady=(70, 10))


def change(value: str) -> None:
    blur = round(float(value))
    glass.change(blur)
    label.configure(text=f"Blur: {blur}")


slider = ttk.Scale(root, to=100, length=360)
slider.set(70)
slider.configure(command=change)
slider.pack()

behind = ColorBehind(int(root.wm_frame(), 16))  # also hides the window from screenshots
now = [255, 255, 255]


def follow() -> None:
    """Every 2 seconds, fade to the colour behind the window in 40 small steps."""
    start, goal = list(now), bytes.fromhex((behind.read() or "#ffffff")[1:])

    def fade(step: int) -> None:
        now[:] = [round(a + (b - a) * step / 40) for a, b in zip(start, goal)]
        label.configure(fg="#" + bytes(now).hex())
        root.after(50, fade, step + 1) if step < 40 else follow()

    fade(1)


follow()
root.mainloop()
