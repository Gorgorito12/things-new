"""What a game folder holds: the exe, the other UHC.dll, our dinput8.dll and its version, and whether the game runs.

Windows only (ctypes); every function also works, with less information, where a call fails.
"""
import ctypes
import hashlib
import os
import pathlib
import re
from ctypes import wintypes

STOCK_EXE_SHA256 = "b1a1dab7264d2db72e8f8ae1df1e419eecc223b40db00c9d1013a3bc77611d9d"
OUR_PRODUCT = "engine-ext"


def file_version(path):
    """{"ProductName": ..., "FileVersion": ..., ...} from a file's Windows version resource, or {}."""
    path = str(path)
    try:
        ver = ctypes.WinDLL("version", use_last_error=True)
    except OSError:
        return {}
    size = ver.GetFileVersionInfoSizeW(path, None)
    if not size:
        return {}
    buf = ctypes.create_string_buffer(size)
    if not ver.GetFileVersionInfoW(path, 0, size, buf):
        return {}
    ptr, length = ctypes.c_void_p(), wintypes.UINT()
    langs = []
    if ver.VerQueryValueW(buf, "\\VarFileInfo\\Translation", ctypes.byref(ptr), ctypes.byref(length)) and length.value:
        raw = ctypes.string_at(ptr.value, length.value)
        for i in range(0, len(raw) - 3, 4):
            lang, page = int.from_bytes(raw[i:i + 2], "little"), int.from_bytes(raw[i + 2:i + 4], "little")
            langs.append(f"{lang:04x}{page:04x}")
    langs += ["040904b0", "040904e4", "000004b0"]
    out = {}
    for name in ("ProductName", "FileVersion", "ProductVersion", "FileDescription", "OriginalFilename",
                 "InternalName"):
        for lang in langs:
            if ver.VerQueryValueW(buf, f"\\StringFileInfo\\{lang}\\{name}", ctypes.byref(ptr), ctypes.byref(length)) \
                    and length.value:
                out[name] = ctypes.wstring_at(ptr.value, length.value).rstrip("\0")
                break
    return out


def dll_strings(path, limit=4 << 20):
    """Names of other DLLs a DLL mentions (ASCII or UTF-16), lowercase: a mod's proxy names the DLL it loads."""
    try:
        data = pathlib.Path(path).read_bytes()[:limit]
    except OSError:
        return set()
    names = {m.group(0).decode("ascii").lower() for m in re.finditer(rb"[A-Za-z0-9_\-.]{1,60}\.dll", data)}
    names |= {m.group(0).decode("utf-16-le").lower() for m in re.finditer(rb"(?:[A-Za-z0-9_\-.]\x00){1,60}\.\x00d\x00l\x00l\x00", data)}
    return {n.strip() for n in names}


class GameFolder:
    """A snapshot of what one folder holds; call `refresh()` after a change."""

    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self.refresh()

    def refresh(self):
        f = self.folder
        self.exists = f.is_dir()
        self.exe = f / "age3y.exe"
        self.has_exe = self.exe.is_file()
        self.exe_sha256 = None
        self.under_steamapps = "steamapps" in str(f.resolve() if self.exists else f).lower()
        self.other_uhc = (f / "uhc.dll").is_file()
        self.other_uhc_info = file_version(f / "uhc.dll") if self.other_uhc else {}
        self.dinput8 = f / "dinput8.dll"
        self.dinput8_info = file_version(self.dinput8) if self.dinput8.is_file() else {}
        self.engine_ext = (f / "engine-ext").is_dir()
        self.cfg = f / "engine-ext" / "engine-ext.cfg"
        self.log = f / "engine-ext" / "engine-ext.log"
        return self

    @property
    def is_game(self):
        return self.has_exe

    @property
    def dinput8_state(self):
        """"none", "ours" or "foreign"."""
        if not self.dinput8.is_file():
            return "none"
        return "ours" if self.dinput8_info.get("ProductName") == OUR_PRODUCT else "foreign"

    @property
    def dinput8_version(self):
        return self.dinput8_info.get("FileVersion") if self.dinput8_state == "ours" else None

    def exe_kind(self):
        """"stock" (Steam's exe), "loader" (patched to load a UHC.dll) or "other"."""
        if not self.has_exe:
            return None
        if self.exe_sha256 is None:
            self.exe_sha256 = hashlib.sha256(self.exe.read_bytes()).hexdigest()
        if self.exe_sha256 == STOCK_EXE_SHA256:
            return "stock"
        data = self.exe.read_bytes()
        return "loader" if b"UHC.dll" in data and b"_UHCMain@0" in data else "other"

    def foreign_target(self):
        """For a foreign dinput8.dll: a DLL of this folder that it names (what preloadDll should load), or None."""
        if self.dinput8_state != "foreign":
            return None
        here = {p.name.lower(): p.name for p in self.folder.glob("*.dll")}
        skip = {"dinput8.dll", "kernel32.dll", "user32.dll", "uhc.dll"}
        for name in sorted(dll_strings(self.dinput8)):
            if name in here and name not in skip:
                return here[name]
        return None

    def running(self):
        """Process IDs of a game exe (age3*.exe) started from this folder."""
        return [pid for pid, exe in processes() if exe and os.path.normcase(os.path.dirname(exe)) ==
                os.path.normcase(str(self.folder.resolve())) and os.path.basename(exe).lower().startswith("age3")]


def processes():
    """[(pid, full path of its exe or None)] for every process (Toolhelp32 and QueryFullProcessImageNameW)."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.OpenProcess.restype = wintypes.HANDLE
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    if snap in (None, wintypes.HANDLE(-1).value):
        return []
    out = []
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        ok = k32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            pid, path = entry.th32ProcessID, None
            if entry.szExeFile.lower().startswith("age3"):
                h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
                if h:
                    buf = ctypes.create_unicode_buffer(1024)
                    size = wintypes.DWORD(1024)
                    if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                        path = buf.value
                    k32.CloseHandle(h)
            out.append((pid, path))
            ok = k32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        k32.CloseHandle(snap)
    return out


def candidates(extra=()):
    """Folders that may be the game folder, best first: the given ones, the current folder, the program's own
    folder. Only folders with an age3y.exe are returned. The Steam install is never searched for."""
    import sys
    seen, out = set(), []
    for c in list(extra) + [os.getcwd(), os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False)
                                                                      else sys.argv[0] or "."))]:
        if not c:
            continue
        p = pathlib.Path(c)
        key = os.path.normcase(str(p.resolve())) if p.exists() else None
        if key and key not in seen and (p / "age3y.exe").is_file():
            seen.add(key)
            out.append(p)
    return out
