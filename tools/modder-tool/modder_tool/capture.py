"""A PNG of a window, through PrintWindow (works on a covered window; no screen grab, no mouse). Standard library only."""
import ctypes
import struct
import zlib
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")
dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
user32.GetAncestor.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetWindowDC.restype = wintypes.HDC
user32.GetWindowDC.argtypes = [wintypes.HWND]
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p,
                            ctypes.c_void_p, wintypes.UINT]
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.DeleteDC.argtypes = [wintypes.HDC]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


def png(width, height, rgb_rows):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\0" + row for row in rgb_rows)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def grab(hwnd):
    """(left, top, width, height, rgb rows) of the top-level window that holds hwnd (frame included)."""
    top = user32.GetAncestor(hwnd, 2) or hwnd  # GA_ROOT
    rect = wintypes.RECT()
    user32.GetWindowRect(top, ctypes.byref(rect))
    w, h = rect.right - rect.left, rect.bottom - rect.top
    wdc = user32.GetWindowDC(top)
    mdc = gdi32.CreateCompatibleDC(wdc)
    bmp = gdi32.CreateCompatibleBitmap(wdc, w, h)
    old = gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(top, mdc, 2)  # PW_RENDERFULLCONTENT
    info = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(info), 0)
    gdi32.SelectObject(mdc, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(top, wdc)
    data = buf.raw
    # the visible frame (Windows 10 and 11 draw no border in the outer pixels of the window rectangle: they are black
    # in a PrintWindow image)
    vis = wintypes.RECT()
    if dwmapi.DwmGetWindowAttribute(top, 9, ctypes.byref(vis), ctypes.sizeof(vis)) != 0             or not (rect.left <= vis.left < vis.right <= rect.right and rect.top <= vis.top < vis.bottom <= rect.bottom):
        vis = rect  # no frame bounds, or in other units (a process that is not DPI aware): the whole rectangle
    x0, y0 = max(0, vis.left - rect.left), max(0, vis.top - rect.top)
    x1, y1 = min(w, vis.right - rect.left), min(h, vis.bottom - rect.top)
    rows = []
    for y in range(y0, y1):
        line = data[(y * w + x0) * 4:(y * w + x1) * 4]
        row = bytearray((x1 - x0) * 3)
        row[0::3], row[1::3], row[2::3] = line[2::4], line[1::4], line[0::4]
        rows.append(row)
    return rect.left + x0, rect.top + y0, x1 - x0, y1 - y0, rows


def window_png(hwnd, path, over=()):
    """Saves the top-level window that holds hwnd (frame included) as a PNG, with the windows of `over` (hwnds of
    dialogs, a drop-down list) drawn on it where they are on the screen; the picture grows to hold one that reaches
    outside the window (the rest of that margin is grey). Returns (width, height)."""
    shots = [grab(hwnd)] + [grab(o) for o in over]
    left = min(s[0] for s in shots)
    top = min(s[1] for s in shots)
    right = max(s[0] + s[2] for s in shots)
    bottom = max(s[1] + s[3] for s in shots)
    w, h = right - left, bottom - top
    rows = [bytearray(bytes([128]) * (w * 3)) for _ in range(h)]
    for sl, st, sw, sh, srows in shots:
        x0 = sl - left
        for y in range(sh):
            rows[st - top + y][x0 * 3:(x0 + sw) * 3] = srows[y]
    with open(path, "wb") as f:
        f.write(png(w, h, [bytes(r) for r in rows]))
    return w, h
