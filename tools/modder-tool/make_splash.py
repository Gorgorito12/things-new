"""Draws media/splash.png, the picture the exe shows while it unpacks (PyInstaller --splash): the program's name and
"Starting...", plain, in the dark theme's colours (the window starts in Dark: no light flash before it). Run
it again only to change the picture (it opens a small window for a moment).

    python -I tools/modder-tool/make_splash.py
"""
import pathlib
import sys
import tkinter as tk

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from modder_tool import capture  # noqa: E402

W, H = 440, 150


def main():
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)  # the picture in screen pixels, 440 x 150
    root = tk.Tk()
    root.tk.call("tk", "scaling", 96 / 72)
    root.overrideredirect(True)
    root.geometry(f"{W}x{H}+80+80")
    c = tk.Canvas(root, width=W, height=H, highlightthickness=0, background="#202020")
    c.pack()
    c.create_rectangle(0, 0, W - 1, H - 1, outline="#4d4d4d")
    c.create_rectangle(0, 0, 6, H, fill="#4c9be8", outline="")
    c.create_text(32, 52, text="Engine Ext Manager", anchor="w", font=("Segoe UI", 20, "bold"), fill="#e6e6e6")
    c.create_text(33, 92, text="engine-ext (dinput8.dll) and the WoL packs", anchor="w", font=("Segoe UI", 10),
                  fill="#a8a8a8")
    c.create_text(33, 122, text="Starting…", anchor="w", font=("Segoe UI", 10), fill="#6cb4ff")
    root.update()
    root.after(300)
    root.update()
    out = HERE / "media" / "splash.png"
    w, h = capture.window_png(c.winfo_id(), str(out))
    root.destroy()
    print(f"{out} ({w}x{h})")


if __name__ == "__main__":
    main()
