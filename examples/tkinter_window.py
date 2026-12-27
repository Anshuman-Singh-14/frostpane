"""Glass on a Tkinter window."""

import tkinter
from tkinter import ttk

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
root.mainloop()
