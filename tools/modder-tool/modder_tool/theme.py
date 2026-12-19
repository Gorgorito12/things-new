"""Light and dark: the palettes, the ttk styles, the Windows title bar and the tick-box pictures.

The setting (settings.json "theme") is "dark" (the default, when nothing is saved), "light" or "system". "system"
follows Windows' app
theme: HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize, AppsUseLightTheme (0 = dark); the
window reads it again every few seconds, so a change in Windows' settings shows without a restart.

Light is the look the program always had (the "vista" theme, the same colours). Dark is a palette on the "clam"
theme, which lets every part be coloured. Every text colour of both palettes is listed with its contrast in
tools/modder-tool/README.md; body and muted text meet WCAG AA (4.5:1) on their backgrounds.
"""
import ctypes
import sys

CHOICES = ("dark", "light", "system")  # the Theme list's order: the default first
DEFAULT = "dark"
LABELS = {"system": "System", "light": "Light", "dark": "Dark"}

LIGHT = {
    "bg": "#f0f0f0", "surface": "#ffffff", "fg": "#000000", "muted": "#555555", "link": "#0b5cad",
    "log_bg": "#fbfbfb", "applied": "#1e7d32", "partial": "#b26a00", "failed": "#a00000",
    "warn_bg": "#fff4ce", "warn_fg": "#5c3c00", "warn_link": "#0b5cad", "err_bg": "#fde7e9", "err_fg": "#8a0000",
    "note_bg": "#e5f1fb", "note_fg": "#00315c", "note_link": "#0b5cad",
    "box_border": "#5f5f5f", "box_fill": "#ffffff", "box_on": "#0b5cad", "box_mark": "#ffffff",
}
DARK = {
    "bg": "#202020", "surface": "#2b2b2b", "raised": "#333333", "hover": "#3d3d3d", "pressed": "#474747",
    "border": "#4d4d4d", "fg": "#e6e6e6", "muted": "#a8a8a8", "disabled": "#7a7a7a", "link": "#6cb4ff",
    "log_bg": "#2b2b2b", "select": "#1f4f80", "select_fg": "#ffffff", "heading": "#2f2f2f",
    "applied": "#6fcf73", "partial": "#f0a742", "failed": "#ff8a8a",
    "warn_bg": "#3a3115", "warn_fg": "#ffe08a", "warn_link": "#8cc4ff", "err_bg": "#45242a", "err_fg": "#ffb4b9",
    "note_bg": "#15324e", "note_fg": "#d6eaff", "note_link": "#8cc4ff",
    "progress": "#3c9a40", "box_border": "#9a9a9a", "box_fill": "#2b2b2b", "box_on": "#4c9be8", "box_mark": "#ffffff",
}


def system_dark(read=None):
    """True when Windows' apps use the dark theme. `read` (for the tests) replaces the registry read: it returns
    AppsUseLightTheme, or raises OSError."""
    try:
        if read is None:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                value = winreg.QueryValueEx(k, "AppsUseLightTheme")[0]
        else:
            value = read()
        return int(value) == 0
    except (OSError, ValueError, TypeError, ImportError):
        return False  # no such value (Windows 8, Wine): light


def normalise(choice):
    """The saved choice, or the default (Dark) when there is none or it is not one of the three."""
    choice = str(choice or DEFAULT).lower()
    return choice if choice in CHOICES else DEFAULT


def resolve(choice, read=None):
    """"light" or "dark" for a setting."""
    choice = normalise(choice)
    if choice == "system":
        return "dark" if system_dark(read) else "light"
    return choice


def palette(mode):
    return DARK if mode == "dark" else LIGHT


def luminance(colour):
    c = colour.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))

    def f(x):
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4

    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(fg, bg):
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def title_bar(window, dark):
    """The Windows title bar of a Tk window in dark or light (DWMWA_USE_IMMERSIVE_DARK_MODE: 20, 19 before Windows
    10 20H1). Does nothing elsewhere."""
    if sys.platform != "win32":
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id()) or window.winfo_id()
        value = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
        # the frame is redrawn when the window is activated or resized; a 1-pixel nudge redraws it now
        ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)
    except (AttributeError, OSError):
        pass


_CHECKS = {}  # the dark check boxes' pictures, made once (a ttk image element keeps the names it was made with)


def box_images(tk, mode, size, disabled=False, gap=0):
    """(unticked, ticked) PhotoImages of the tick column and of the dark check boxes, drawn for the palette (no
    files); disabled: dimmed."""
    p = dict(palette(mode))
    if disabled:
        p.update(box_border=p.get("border", "#bcbcbc"), box_fill=p["bg"], box_on=p.get("disabled", "#9a9a9a"),
                 box_mark=p["bg"])
    size = max(11, int(size))
    imgs = []
    for on in (False, True):
        img = tk.PhotoImage(width=size + gap, height=size)  # the gap at the right stays transparent
        img.put(p["box_border"], to=(0, 0, size, size))
        img.put(p["box_on"] if on else p["box_fill"], to=(1, 1, size - 1, size - 1))
        if on:  # a check mark: down from the left third, then up to the top right
            t = max(1, size // 8)
            pts = []
            x0, y0 = size * 0.22, size * 0.52
            xm, ym = size * 0.42, size * 0.72
            x1, y1 = size * 0.78, size * 0.30
            steps = size * 3
            for i in range(steps + 1):
                f = i / steps
                pts.append((x0 + (xm - x0) * f, y0 + (ym - y0) * f))
                pts.append((xm + (x1 - xm) * f, ym + (y1 - ym) * f))
            for x, y in pts:
                xi, yi = int(round(x)), int(round(y))
                img.put(p["box_mark"], to=(xi, yi, min(size - 1, xi + t), min(size - 1, yi + t)))
        imgs.append(img)
    return imgs[0], imgs[1]


def apply(root, style, mode, px):
    """The ttk styles for a mode. Light: the "vista" theme and the colours the program always had. Dark: "clam" with
    the dark palette on every element the window uses."""
    p = palette(mode)
    if mode == "light":
        if "vista" in style.theme_names():
            style.theme_use("vista")
        root.option_clear()
        root.configure(background="SystemButtonFace")
    else:
        style.theme_use("clam")
        style.configure(".", background=p["bg"], foreground=p["fg"], fieldbackground=p["surface"],
                        bordercolor=p["border"], darkcolor=p["bg"], lightcolor=p["bg"], troughcolor=p["bg"],
                        selectbackground=p["select"], selectforeground=p["select_fg"], insertcolor=p["fg"],
                        focuscolor=p["link"], arrowcolor=p["fg"])
        style.map(".", foreground=[("disabled", p["disabled"])], background=[("disabled", p["bg"])])
        style.configure("TFrame", background=p["bg"])
        style.configure("TLabel", background=p["bg"], foreground=p["fg"])
        style.configure("TLabelframe", background=p["bg"], bordercolor=p["border"], lightcolor=p["bg"],
                        darkcolor=p["bg"])
        style.configure("TLabelframe.Label", background=p["bg"], foreground=p["fg"])
        style.configure("TButton", background=p["raised"], foreground=p["fg"], bordercolor=p["border"],
                        lightcolor=p["raised"], darkcolor=p["raised"], padding=(8, 3))
        style.map("TButton", background=[("disabled", p["bg"]), ("pressed", p["pressed"]), ("active", p["hover"])],
                  foreground=[("disabled", p["disabled"])],
                  lightcolor=[("pressed", p["pressed"]), ("active", p["hover"])],
                  darkcolor=[("pressed", p["pressed"]), ("active", p["hover"])],
                  bordercolor=[("focus", p["link"])])
        for w in ("TCheckbutton", "TRadiobutton"):
            style.configure(w, background=p["bg"], foreground=p["fg"], indicatorbackground=p["surface"],
                            indicatorforeground=p["fg"], upperbordercolor=p["box_border"],
                            lowerbordercolor=p["box_border"], indicatorsize=px(14), indicatormargin=(0, 0, px(6), 0))
            style.map(w, background=[("active", p["bg"])], foreground=[("disabled", p["disabled"])],
                      indicatorbackground=[("selected", p["box_on"]), ("disabled", p["bg"]), ("active", p["hover"])],
                      indicatorforeground=[("selected", "#ffffff")])
        import tkinter
        if not _CHECKS:
            off, on = box_images(tkinter, "dark", px(14), gap=px(6))
            doff, don = box_images(tkinter, "dark", px(14), disabled=True, gap=px(6))
            _CHECKS.update(off=off, on=on, doff=doff, don=don)
        try:  # the check boxes: the tick column's pictures (clam's own tick is an X)
            style.element_create("Themed.Checkbutton.indicator", "image", _CHECKS["off"],
                                 ("disabled", "selected", _CHECKS["don"]), ("disabled", _CHECKS["doff"]),
                                 ("selected", _CHECKS["on"]), sticky="")
        except tkinter.TclError:
            pass  # made at an earlier switch to dark
        style.layout("TCheckbutton", [("Checkbutton.padding", {"sticky": "nswe", "children": [
            ("Themed.Checkbutton.indicator", {"side": "left", "sticky": ""}),
            ("Checkbutton.focus", {"side": "left", "sticky": "w", "children": [
                ("Checkbutton.label", {"sticky": "nswe"})]})]})])
        for w in ("TEntry", "TSpinbox", "TCombobox"):
            style.configure(w, fieldbackground=p["surface"], foreground=p["fg"], background=p["raised"],
                            bordercolor=p["border"], lightcolor=p["surface"], darkcolor=p["surface"],
                            arrowcolor=p["fg"], insertcolor=p["fg"])
            style.map(w, fieldbackground=[("readonly", p["surface"]), ("disabled", p["bg"])],
                      foreground=[("disabled", p["disabled"])], bordercolor=[("focus", p["link"])],
                      background=[("active", p["hover"])], arrowcolor=[("disabled", p["disabled"])])
        root.option_add("*TCombobox*Listbox.background", p["surface"])
        root.option_add("*TCombobox*Listbox.foreground", p["fg"])
        root.option_add("*TCombobox*Listbox.selectBackground", p["select"])
        root.option_add("*TCombobox*Listbox.selectForeground", p["select_fg"])
        style.configure("TNotebook", background=p["bg"], bordercolor=p["border"], lightcolor=p["bg"],
                        darkcolor=p["bg"], tabmargins=(2, 4, 2, 0))
        style.configure("TNotebook.Tab", background=p["raised"], foreground=p["muted"], bordercolor=p["border"],
                        lightcolor=p["raised"], darkcolor=p["raised"], padding=(10, 4))
        style.map("TNotebook.Tab", background=[("selected", p["bg"]), ("active", p["hover"])],
                  foreground=[("selected", p["fg"]), ("active", p["fg"])],
                  lightcolor=[("selected", p["bg"])], darkcolor=[("selected", p["bg"])])
        style.configure("Treeview", background=p["surface"], fieldbackground=p["surface"], foreground=p["fg"],
                        bordercolor=p["border"], lightcolor=p["surface"], darkcolor=p["surface"])
        style.map("Treeview", background=[("selected", p["select"])], foreground=[("selected", p["select_fg"])])
        style.configure("Treeview.Heading", background=p["heading"], foreground=p["fg"], bordercolor=p["border"],
                        lightcolor=p["heading"], darkcolor=p["heading"], relief="flat")
        style.map("Treeview.Heading", background=[("active", p["hover"])])
        style.configure("TScrollbar", background=p["raised"], troughcolor=p["bg"], bordercolor=p["bg"],
                        arrowcolor=p["muted"], lightcolor=p["raised"], darkcolor=p["raised"], gripcount=0)
        style.map("TScrollbar", background=[("active", p["hover"]), ("pressed", p["pressed"])],
                  arrowcolor=[("disabled", p["disabled"])])
        style.configure("Horizontal.TProgressbar", background=p["progress"], troughcolor=p["surface"],
                        bordercolor=p["border"], lightcolor=p["progress"], darkcolor=p["progress"])
        root.configure(background=p["bg"])
        style.configure("Title.TLabel", foreground=p["fg"])
        style.configure("Next.TLabel", foreground=p["fg"])
    style.configure("Title.TLabel", font=("Segoe UI", 11, "bold"))
    style.configure("Muted.TLabel", foreground=p["muted"])
    style.configure("Done.TLabel", foreground=p["applied"])
    style.configure("Link.TLabel", foreground=p["link"])
    style.configure("LinkHover.TLabel", foreground=p["link"], font=("Segoe UI", 9, "underline"))
    style.configure("WarnLink.TLabel", background=p["warn_bg"], foreground=p["warn_link"])
    style.configure("WarnLinkHover.TLabel", background=p["warn_bg"], foreground=p["warn_link"],
                    font=("Segoe UI", 9, "underline"))
    style.configure("Next.TLabel", font=("Segoe UI", 9, "bold"))
    style.configure("Key.TCheckbutton", font=("Segoe UI", 9, "bold"))
    style.configure("Warn.TFrame", background=p["warn_bg"])
    style.configure("Warn.TLabel", background=p["warn_bg"], foreground=p["warn_fg"])
    style.configure("WarnTitle.TLabel", background=p["warn_bg"], foreground=p["warn_fg"], font=("Segoe UI", 11, "bold"))
    style.configure("Warn.TCheckbutton", background=p["warn_bg"], foreground=p["warn_fg"])
    style.map("Warn.TCheckbutton", background=[("active", p["warn_bg"])])
    style.configure("Err.TFrame", background=p["err_bg"])
    # the search boxes' placeholder, drawn over the entry's field (light: the vista field is white)
    style.configure("Placeholder.TLabel", background=p["surface"], foreground=p["muted"])
    style.configure("Note.TFrame", background=p["note_bg"])
    style.configure("Note.TLabel", background=p["note_bg"], foreground=p["note_fg"])
    style.configure("NoteLink.TLabel", background=p["note_bg"], foreground=p["note_link"])
    style.configure("NoteLinkHover.TLabel", background=p["note_bg"], foreground=p["note_link"],
                    font=("Segoe UI", 9, "underline"))
    style.configure("Err.TLabel", background=p["err_bg"], foreground=p["err_fg"])
    style.configure("Treeview", rowheight=px(22))
