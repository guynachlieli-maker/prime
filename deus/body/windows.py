"""The hands on Windows itself: programs, windows, sound, mouse, keyboard and the screen."""

import base64
import ctypes
import io
import os
import re
import subprocess
import time
import webbrowser
from ctypes import wintypes
from pathlib import Path

WINDOWS = os.name == "nt"
QUIET = {"creationflags": 0x08000000} if WINDOWS else {}
if WINDOWS:
    user32, kernel32 = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
    user32.GetForegroundWindow.restype = wintypes.HWND
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.GlobalAlloc.restype = kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    user32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    user32.GetClipboardData.restype = ctypes.c_void_p

KEYS = {"enter": 0x0D, "tab": 0x09, "esc": 0x1B, "escape": 0x1B, "space": 0x20, "backspace": 0x08, "delete": 0x2E, "up": 0x26,
        "down": 0x28, "left": 0x25, "right": 0x27, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22, "ctrl": 0x11,
        "control": 0x11, "alt": 0x12, "shift": 0x10, "win": 0x5B, "windows": 0x5B, "insert": 0x2D, "printscreen": 0x2C,
        "play": 0xB3, "next": 0xB0, "previous": 0xB1, "stop": 0xB2, "mute": 0xAD, "volumedown": 0xAE, "volumeup": 0xAF,
        "+": 0xBB, "-": 0xBD, ",": 0xBC, ".": 0xBE, "/": 0xBF, ";": 0xBA, "[": 0xDB, "]": 0xDD,
        **{f"f{n}": 0x6F + n for n in range(1, 13)}}
_EXTENDED = {0x2E, 0x26, 0x28, 0x25, 0x27, 0x24, 0x23, 0x21, 0x22, 0x5B, 0x2D, 0x2C, 0xB3, 0xB0, 0xB1, 0xB2, 0xAD, 0xAE, 0xAF}


# -- Windows -----------------------------------------------------------------

def _title(window) -> str:
    text = ctypes.create_unicode_buffer(400)
    user32.GetWindowTextW(window, text, 400)
    return text.value


def _program(window) -> tuple[int, str]:
    number = wintypes.DWORD()
    user32.GetWindowThreadProcessId(window, ctypes.byref(number))
    handle = kernel32.OpenProcess(0x1000, False, number.value)
    if not handle:
        return number.value, ""
    path, size = ctypes.create_unicode_buffer(600), wintypes.DWORD(600)
    kernel32.QueryFullProcessImageNameW(wintypes.HANDLE(handle), 0, path, ctypes.byref(size))
    kernel32.CloseHandle(wintypes.HANDLE(handle))
    return number.value, Path(path.value).stem


def windows() -> list[dict]:
    """Open windows, the front one first."""
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def take(window, _):
        hidden = ctypes.c_int()
        ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(window), 14, ctypes.byref(hidden), 4)
        style = user32.GetWindowLongW(wintypes.HWND(window), -20)
        if user32.IsWindowVisible(wintypes.HWND(window)) and not hidden.value and not style & 0x80 and _title(window):
            number, program = _program(window)
            if number != os.getpid() and program.lower() not in ("textinputhost", "shellexperiencehost") and _title(window) != "Program Manager":
                found.append({"window": window, "title": _title(window), "program": program})
        return True

    user32.EnumWindows(take, 0)
    return found


def front() -> dict:
    window = user32.GetForegroundWindow() if WINDOWS else None
    return {"window": window, "title": _title(window), "program": _program(window)[1]} if window else {"window": None, "title": "", "program": ""}


def _alike(words: str, text: str) -> bool:
    return all(word in text.casefold() for word in words.casefold().split())


def find_window(name: str) -> dict:
    name = {"כרום": "chrome", "דפדפן": "chrome", "אדג": "edge", "וורד": "word", "אקסל": "excel", "ספוטיפיי": "spotify",
            "ווטסאפ": "whatsapp", "וואטסאפ": "whatsapp", "סייר": "explorer", "פנקס רשימות": "notepad"}.get(name.strip(), name)
    for item in windows():
        if _alike(name, item["title"] + " " + item["program"]):
            return item
    raise ValueError(f"No open window is called {name}")


def to_front(name: str) -> dict:
    item = find_window(name)
    window = wintypes.HWND(item["window"])
    if user32.IsIconic(window):
        user32.ShowWindow(window, 9)
    _key(0x12, False)  # Windows lets a program change the front window only while a key is used.
    user32.SetForegroundWindow(window)
    _key(0xE8, False)  # A key that does nothing. Alt alone would open the menu, which swallows the next letter.
    _key(0xE8, True)
    _key(0x12, True)
    time.sleep(0.25)
    if front()["window"] != item["window"]:  # Windows refused. A window that is opened again comes to the front.
        user32.ShowWindow(window, 6)
        user32.ShowWindow(window, 9)
        time.sleep(0.4)
    return {"front": front()["title"]}


def close_window(name: str) -> dict:
    """As if the X was pressed. Programs still ask about work that was not saved."""
    item = find_window(name)
    user32.PostMessageW(wintypes.HWND(item["window"]), 0x0010, 0, 0)
    time.sleep(0.8)
    still = any(other["window"] == item["window"] for other in windows())
    return {"closed": item["title"]} if not still else {"asked_to_close": item["title"], "note": "It is still open, perhaps asking to save"}


def arrange(action: str, name: str = "") -> dict:
    if action == "desktop":
        hotkey("win+d")
    else:
        window = wintypes.HWND((find_window(name) if name else front())["window"])
        if action in ("left", "right"):
            user32.ShowWindow(window, 9)
            to_front(name) if name else None
            hotkey("win+" + action)
        else:
            user32.ShowWindow(window, {"minimize": 6, "maximize": 3, "restore": 9}[action])
    return {"done": action}


# -- Programs, sites, files ----------------------------------------------------

def _start_menu() -> dict[str, str]:
    """Name to identity of everything in the Start menu."""
    found = subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                            "Get-StartApps | ForEach-Object { $_.Name + \"`t\" + $_.AppID }"],
                           capture_output=True, encoding="utf-8", errors="replace", timeout=40, **QUIET).stdout
    return dict(line.split("\t", 1) for line in found.splitlines() if "\t" in line)


_apps: dict[str, str] = {}
_HEBREW = {"כרום": "chrome", "אדג": "edge", "ספוטיפיי": "spotify", "ווטסאפ": "whatsapp", "וואטסאפ": "whatsapp", "וורד": "word",
           "אקסל": "excel", "פאוורפוינט": "powerpoint", "מחשבון": "calculator", "פנקס רשימות": "notepad", "דיסקורד": "discord",
           "טלגרם": "telegram", "סטים": "steam", "הגדרות": "settings", "מצלמה": "camera", "צייר": "paint", "קפקאט": "capcut",
           "זום": "zoom", "אובס": "obs studio", "ויזואל סטודיו קוד": "visual studio code", "קלוד": "claude", "יומן": "calendar"}


def open_app(name: str) -> dict:
    wanted = _HEBREW.get(name.strip(), name.strip()).casefold()
    for again in (False, True):
        if again or not _apps:
            _apps.clear()
            _apps.update(_start_menu())
        fits = [n for n in _apps if _alike(wanted, n) or wanted == n.casefold()]
        if fits:
            best = min(fits, key=lambda n: (n.casefold() != wanted, not n.casefold().startswith(wanted), "uninstall" in n.casefold(), len(n)))
            subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + _apps[best]], **QUIET)
            return {"opened": best}
    raise ValueError(f"No program called {name}. Close names: " + ", ".join(list(_apps)[:80]))


def open_site(url: str) -> dict:
    url = url if re.match(r"https?://", url) else "https://" + url
    if not re.match(r"https?://[^\s]+$", url):
        raise ValueError("Not an address of a site")
    webbrowser.open(url)
    return {"opened": url}


def open_path(path: str) -> dict:
    place = Path(os.path.expandvars(path)).expanduser()
    if not place.exists():
        raise ValueError(f"There is no {path}. Look for it with find_files")
    if place.suffix.lower() in (".exe", ".msi", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".scr", ".reg", ".lnk", ".hta", ".com", ".url"):
        raise ValueError("This is a program, and not a document. Open programs with open_app")
    os.startfile(place)
    return {"opened": str(place)}


# -- Sound -------------------------------------------------------------------

def _endpoint():
    import comtypes
    from comtypes import COMMETHOD, GUID, HRESULT, IUnknown, POINTER

    nothing = ctypes.c_void_p
    def method(name, *kinds):
        return COMMETHOD([], HRESULT, name, *[(["in"], kind) for kind in kinds])

    class Volume(IUnknown):
        _iid_ = GUID("{5CDF2C82-841E-4546-9722-0CF74078229A}")
        _methods_ = [method("RegisterControlChangeNotify", nothing), method("UnregisterControlChangeNotify", nothing),
                     method("GetChannelCount", nothing), method("SetMasterVolumeLevel", ctypes.c_float, nothing),
                     method("SetMasterVolumeLevelScalar", ctypes.c_float, nothing), method("GetMasterVolumeLevel", nothing),
                     COMMETHOD([], HRESULT, "GetMasterVolumeLevelScalar", (["out"], POINTER(ctypes.c_float))),
                     method("SetChannelVolumeLevel", wintypes.UINT, ctypes.c_float, nothing),
                     method("SetChannelVolumeLevelScalar", wintypes.UINT, ctypes.c_float, nothing),
                     method("GetChannelVolumeLevel", wintypes.UINT, nothing), method("GetChannelVolumeLevelScalar", wintypes.UINT, nothing),
                     method("SetMute", wintypes.BOOL, nothing), COMMETHOD([], HRESULT, "GetMute", (["out"], POINTER(wintypes.BOOL)))]

    class Device(IUnknown):
        _iid_ = GUID("{D666063F-1587-4E43-81F1-B948E807363F}")
        _methods_ = [COMMETHOD([], HRESULT, "Activate", (["in"], POINTER(GUID)), (["in"], wintypes.DWORD), (["in"], nothing),
                               (["out"], POINTER(POINTER(IUnknown))))]

    class Devices(IUnknown):
        _iid_ = GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
        _methods_ = [method("EnumAudioEndpoints", wintypes.DWORD, wintypes.DWORD, nothing),
                     COMMETHOD([], HRESULT, "GetDefaultAudioEndpoint", (["in"], wintypes.DWORD), (["in"], wintypes.DWORD),
                               (["out"], POINTER(POINTER(Device))))]

    comtypes.CoInitialize()
    devices = comtypes.CoCreateInstance(GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}"), Devices, comtypes.CLSCTX_ALL)
    return devices.GetDefaultAudioEndpoint(0, 1).Activate(Volume._iid_, comtypes.CLSCTX_ALL, None).QueryInterface(Volume)


def volume(level: int | None = None, change: int = 0, mute: bool | None = None) -> dict:
    import comtypes
    try:
        control = _endpoint()
    except comtypes.COMError:
        raise ValueError("No loudspeaker is connected") from None
    if mute is not None:
        control.SetMute(bool(mute), None)
    if level is not None or change:
        now = control.GetMasterVolumeLevelScalar() * 100
        control.SetMasterVolumeLevelScalar(min(100, max(0, level if level is not None else now + change)) / 100, None)
        if mute is None:
            control.SetMute(False, None)
    return {"volume": round(control.GetMasterVolumeLevelScalar() * 100), "muted": bool(control.GetMute())}


# -- Keyboard and mouse ------------------------------------------------------

class _Key(ctypes.Structure):
    _fields_ = [("vk", ctypes.c_ushort), ("scan", ctypes.c_ushort), ("flags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("extra", ctypes.c_void_p)]


class _Mouse(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("data", ctypes.c_ulong), ("flags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("extra", ctypes.c_void_p)]


class _Either(ctypes.Union):
    _fields_ = [("key", _Key), ("mouse", _Mouse)]


class _Input(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_ulong), ("what", _Either)]


def _put(*inputs: _Input) -> None:
    array = (_Input * len(inputs))(*inputs)
    if user32.SendInput(len(inputs), array, ctypes.sizeof(_Input)) != len(inputs):
        raise OSError("Windows did not accept the input. The window in front may belong to an administrator")


def _key(code: int, up: bool) -> None:
    _put(_Input(1, _Either(key=_Key(code, 0, (2 if up else 0) | (1 if code in _EXTENDED else 0), 0, None))))


def parse_keys(keys: str) -> list[int]:
    names = [part.strip() for part in re.split(r"\+(?=.)", keys.casefold().replace(" ", ""))]
    codes = [KEYS.get(name) or (ord(name.upper()) if re.fullmatch(r"[a-z0-9]", name) else None) for name in names]
    if None in codes:
        raise ValueError(f"Unknown key in {keys}")
    return codes


def hotkey(keys: str) -> dict:
    codes = parse_keys(keys)
    for code in codes:
        _key(code, False)
    for code in reversed(codes):
        _key(code, True)
    return {"pressed": keys}


def clipboard(text: str | None = None) -> str:
    """Reads it, or writes to it."""
    for _ in range(20):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.03)
    else:
        raise OSError("The clipboard is busy")
    try:
        if text is None:
            handle = user32.GetClipboardData(13)
            if not handle:
                return ""
            try:
                return ctypes.wstring_at(kernel32.GlobalLock(handle))
            finally:
                kernel32.GlobalUnlock(handle)
        data = (text + "\0").encode("utf-16-le")
        handle = kernel32.GlobalAlloc(0x0002, len(data))
        ctypes.memmove(kernel32.GlobalLock(handle), data, len(data))
        kernel32.GlobalUnlock(handle)
        user32.EmptyClipboard()
        user32.SetClipboardData(13, handle)
        return text
    finally:
        user32.CloseClipboard()


def type_text(text: str) -> dict:
    """Types into whatever is in front. Long text is pasted, and what was copied before is put back."""
    if len(text) > 120:
        before = clipboard()
        clipboard(text)
        hotkey("ctrl+v")
        time.sleep(0.4)
        clipboard(before)
        return {"typed": len(text)}
    units = text.replace("\n", "\r").encode("utf-16-le")
    for i in range(0, len(units), 2):
        code = int.from_bytes(units[i:i + 2], "little")
        if code == 13:  # A new line, without sending the message.
            hotkey("shift+enter")
            continue
        _put(_Input(1, _Either(key=_Key(0, code, 4, 0, None))), _Input(1, _Either(key=_Key(0, code, 6, 0, None))))
        time.sleep(0.004)
    return {"typed": len(text)}


def scroll(amount: int) -> dict:
    for _ in range(abs(amount)):
        _put(_Input(0, _Either(mouse=_Mouse(0, 0, (120 if amount > 0 else -120) & 0xFFFFFFFF, 0x0800, 0, None))))
        time.sleep(0.02)
    return {"scrolled": amount}


def click_at(x: int, y: int, button: str = "left", double: bool = False) -> None:
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.05)
    down, up = (0x0008, 0x0010) if button == "right" else (0x0002, 0x0004)
    for _ in range(2 if double else 1):
        _put(_Input(0, _Either(mouse=_Mouse(0, 0, 0, down, 0, None))), _Input(0, _Either(mouse=_Mouse(0, 0, 0, up, 0, None))))
        time.sleep(0.05)


# -- What is on the screen -----------------------------------------------------

def _automation():
    import comtypes
    comtypes.CoInitialize()
    import uiautomation
    uiautomation.SetGlobalSearchTimeout(2)
    return uiautomation


def controls(seconds: float = 2.5) -> list[dict]:
    """What can be pressed or read in the front window."""
    auto, found, until = _automation(), [], time.monotonic() + seconds
    root = auto.ControlFromHandle(user32.GetForegroundWindow())
    if not root:
        return []
    for control, _depth in auto.WalkControl(root, includeTop=False, maxDepth=40):
        if time.monotonic() > until or len(found) > 600:
            break
        try:
            box, name, kind = control.BoundingRectangle, (control.Name or "").strip(), control.ControlTypeName.removesuffix("Control")
            if box.width() > 0 and box.height() > 0 and not control.IsOffscreen and (name or kind in ("Edit", "ComboBox")):
                found.append({"name": name[:200], "kind": kind, "x": box.xcenter(), "y": box.ycenter(), "control": control})
        except Exception:
            continue
    return found


PRESSED = ("Button", "Hyperlink", "MenuItem", "TabItem", "ListItem", "CheckBox", "RadioButton", "TreeItem", "SplitButton", "ComboBox",
           "Edit", "DataItem", "Image", "Text")


def find_control(name: str) -> dict:
    wanted = name.casefold().strip()
    fits = [c for c in controls() if wanted in c["name"].casefold() and c["kind"] in PRESSED]
    if not fits:
        raise ValueError(f"Nothing called {name} in the front window. Look at the screen and click by place")
    return min(fits, key=lambda c: (c["name"].casefold() != wanted, PRESSED.index(c["kind"]), len(c["name"])))


def name_at(x: int, y: int) -> str:
    """What is under a point, so that a click by place is judged by what it presses."""
    try:
        control = _automation().ControlFromPoint(int(x), int(y))
        for _ in range(3):
            if control and control.Name:
                return f"{control.Name} {control.ControlTypeName}"
            control = control.GetParentControl() if control else None
    except Exception:
        pass
    return ""


def read_window(limit: int = 12_000) -> str:
    auto = _automation()
    root, pieces, size = auto.ControlFromHandle(user32.GetForegroundWindow()), [], 0
    for control in controls(4):
        text = control["name"]
        if control["kind"] in ("Edit", "Document"):
            try:
                text = control["control"].GetPattern(auto.PatternId.TextPattern).DocumentRange.GetText(limit)
            except Exception:
                try:
                    text = control["control"].GetPattern(auto.PatternId.ValuePattern).Value
                except Exception:
                    pass
        text = (text or "").strip()
        if text and (not pieces or text not in pieces[-1]):
            pieces.append(text)
            size += len(text)
            if size > limit:
                break
    return f"{root.Name if root else ''}\n" + "\n".join(pieces)[:limit]


def picture(whole: bool = True) -> tuple[str, tuple[int, int, float]]:
    """The screen as a JPEG, and what turns a place in it into a place on the screen: left, top, scale."""
    from PIL import ImageGrab

    left, top, box = 0, 0, None
    if WINDOWS:
        left, top = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)
        mouse, info = wintypes.POINT(), (wintypes.DWORD * 10)()
        info[0] = 40
        user32.GetCursorPos(ctypes.byref(mouse))
        user32.MonitorFromPoint.restype = wintypes.HMONITOR
        user32.GetMonitorInfoW(wintypes.HMONITOR(user32.MonitorFromPoint(mouse, 2)), ctypes.byref(info))
        box = ctypes.cast(ctypes.byref(info, 4), ctypes.POINTER(wintypes.RECT)).contents
        if not whole:
            user32.GetWindowRect(wintypes.HWND(user32.GetForegroundWindow()), ctypes.byref(box))
        box = (box.left, box.top, box.right, box.bottom)
        left, top = box[0], box[1]
    image = ImageGrab.grab(bbox=box, all_screens=True) if box else ImageGrab.grab()
    scale = min(1.0, 1568 / max(image.size))
    if scale < 1:
        image = image.resize((round(image.width * scale), round(image.height * scale)))
    file = io.BytesIO()
    image.convert("RGB").save(file, "JPEG", quality=82)
    return base64.b64encode(file.getvalue()).decode(), (left, top, scale)


# -- The computer ------------------------------------------------------------

def status() -> dict:
    import shutil

    report: dict = {"front_window": front()["title"]}
    disk = shutil.disk_usage(Path.home().anchor)
    report["disk_free_gb"] = round(disk.free / 1e9)
    if WINDOWS:
        class Memory(ctypes.Structure):
            _fields_ = [("size", wintypes.DWORD), ("load", wintypes.DWORD)] + [(n, ctypes.c_ulonglong) for n in "abcdefg"]

        class Power(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ubyte) for n in ("line", "flag", "percent", "saver")] + [("left", wintypes.DWORD), ("full", wintypes.DWORD)]

        memory, power = Memory(ctypes.sizeof(Memory)), Power()
        kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
        kernel32.GetSystemPowerStatus(ctypes.byref(power))
        report |= {"memory_used_percent": memory.load, "on_for_hours": round(kernel32.GetTickCount64() / 3.6e6, 1)}
        if power.percent <= 100:
            report |= {"battery_percent": power.percent, "charging": power.line == 1}
    return report


def heavy() -> list[dict]:
    """The programs that take the most memory now."""
    found = subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;Get-Process | Group-Object "
                            "ProcessName | ForEach-Object { '{0}|{1}' -f $_.Name, [int](($_.Group | Measure-Object WorkingSet64 -Sum).Sum/1MB) }"],
                           capture_output=True, encoding="utf-8", errors="replace", timeout=40, **QUIET).stdout
    rows = [line.rsplit("|", 1) for line in found.splitlines() if "|" in line]
    return [{"program": n, "memory_mb": int(m)} for n, m in sorted(rows, key=lambda r: -int(r[1]))[:8]]


def idle_seconds() -> float:
    """How long nobody touched the mouse or the keyboard."""
    if not WINDOWS:
        return 0.0
    last = (wintypes.DWORD * 2)(8, 0)
    user32.GetLastInputInfo(ctypes.byref(last))
    return ((kernel32.GetTickCount() - last[1]) & 0xFFFFFFFF) / 1000


def lock() -> dict:
    user32.LockWorkStation()
    return {"locked": True}


# -- Being a program that is always there --------------------------------------

def cores() -> int:
    """Real ones. Two threads on the same core only disturb each other."""
    if WINDOWS:
        size = wintypes.DWORD()
        kernel32.GetLogicalProcessorInformation(None, ctypes.byref(size))
        table = ctypes.create_string_buffer(size.value)
        if kernel32.GetLogicalProcessorInformation(table, ctypes.byref(size)):
            found = sum(table.raw[at + 8:at + 12] == bytes(4) for at in range(0, size.value, 32))  # Kind 0 is a core.
            if found:
                return found
    return max(1, (os.cpu_count() or 4) // 2)


def full_speed() -> None:
    """Windows slows down programs without a window in front. He must answer at once."""
    if WINDOWS:
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        me, state = wintypes.HANDLE(kernel32.GetCurrentProcess()), (wintypes.DWORD * 3)(1, 1, 0)
        kernel32.SetProcessInformation(me, 4, ctypes.byref(state), 12)
        kernel32.SetPriorityClass(me, 0x8000)
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))


def hotkeys(wanted: dict[str, str], pressed) -> None:
    """Keys that work from everywhere."""
    if not WINDOWS:
        return
    import threading

    def run() -> None:
        names = list(wanted)
        for number, name in enumerate(names):
            codes = parse_keys(wanted[name])
            marks = sum({0x12: 1, 0x11: 2, 0x10: 4, 0x5B: 8}.get(code, 0) for code in codes)
            if not user32.RegisterHotKey(None, number + 1, marks | 0x4000, codes[-1]):
                import logging
                logging.getLogger("windows").warning("%s is taken by another program", wanted[name])
        message = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == 0x0312 and 0 < message.wParam <= len(names):
                pressed(names[message.wParam - 1])

    threading.Thread(target=run, daemon=True, name="hotkeys").start()
