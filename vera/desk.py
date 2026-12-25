"""Hands on the desktop itself: windows, keys, typing, the recycle bin, power."""
import ctypes
import os
import re
import subprocess
import time
from ctypes import wintypes as w

user, dwm = ctypes.WinDLL("user32"), ctypes.WinDLL("dwmapi")
user.SetForegroundWindow.argtypes = (w.HWND,)
user.GetForegroundWindow.restype = w.HWND
user.PostMessageW.argtypes = (w.HWND, w.UINT, w.WPARAM, w.LPARAM)
CTRL, SHIFT, WIN = 0x11, 0x10, 0x5B
KEYS = {"save": (CTRL, 0x53), "copy": (CTRL, 0x43), "paste": (CTRL, 0x56), "undo": (CTRL, 0x5A), "show_desktop": (WIN, 0x44), "enter": (0x0D,)}


class KeyInput(ctypes.Structure):
    _fields_ = [("vk", w.WORD), ("scan", w.WORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]


class Input(ctypes.Structure):
    _fields_ = [("type", w.DWORD), ("key", KeyInput), ("pad", ctypes.c_ubyte * 8)]  # as large as with a mouse event


def send(*events):
    """events: (virtual key, unicode character, released)"""
    items = (Input * len(events))(*[Input(1, KeyInput(vk, ch, (2 if up else 0) | (4 if ch else 0), 0, 0)) for vk, ch, up in events])
    return user.SendInput(len(items), items, ctypes.sizeof(Input)) == len(items)


def combination(*keys):
    return send(*[(k, 0, False) for k in keys], *[(k, 0, True) for k in reversed(keys)])


def windows():
    """[(handle, title, program)] from the topmost down, without Tortilla herself."""
    found = []

    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def look(window, _):
        pid, cloaked, title = w.DWORD(), w.DWORD(), ctypes.create_unicode_buffer(300)
        user.GetWindowThreadProcessId(w.HWND(window), ctypes.byref(pid))
        user.GetWindowTextW(w.HWND(window), title, 300)
        dwm.DwmGetWindowAttribute(w.HWND(window), 14, ctypes.byref(cloaked), 4)
        if (pid.value != os.getpid() and title.value and title.value != "Program Manager" and not cloaked.value
                and user.IsWindowVisible(w.HWND(window)) and not user.GetWindowLongW(w.HWND(window), -20) & 0x80):
            found.append((window, title.value, program(pid.value)))
        return True

    user.EnumWindows(look, 0)
    return found


def program(pid):
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = w.HANDLE
    process, path, size = kernel.OpenProcess(0x1000, False, pid), ctypes.create_unicode_buffer(500), w.DWORD(500)
    if not process:
        return ""
    kernel.QueryFullProcessImageNameW(w.HANDLE(process), 0, path, ctypes.byref(size))
    kernel.CloseHandle(w.HANDLE(process))
    return re.sub(r"\.exe$", "", os.path.basename(path.value), flags=re.I)


def focus(window):
    """Bring a window to the front. False if Windows did not allow it: then nothing may be typed."""
    if user.IsIconic(w.HWND(window)):
        user.ShowWindow(w.HWND(window), 9)
    if user.GetForegroundWindow() == window:
        return True
    send((0xE8, 0, False), (0xE8, 0, True))  # an unassigned key: Windows lets the last program with input change the front window
    user.SetForegroundWindow(w.HWND(window))
    for _ in range(20):
        if user.GetForegroundWindow() == window:
            time.sleep(0.1)
            return True
        time.sleep(0.05)
    return False


def type_text(window, text, lines=False):
    """Type into the window. Line breaks become spaces, because Enter would send a message in a messenger; lines=True keeps them."""
    data = (text if lines else " ".join(text.split())).encode("utf-16-le")
    for n in range(0, len(data), 2):
        if n % 40 == 0 and user.GetForegroundWindow() != window:
            return False  # the user switched to another window
        code = int.from_bytes(data[n:n + 2], "little")
        if code == 10:
            combination(0x0D)
            time.sleep(0.03)
            continue
        send((0, code, False), (0, code, True))
        time.sleep(0.004)
    return True


class FileOperation(ctypes.Structure):
    _fields_ = [("hwnd", w.HWND), ("what", w.UINT), ("source", w.LPCWSTR), ("target", w.LPCWSTR), ("flags", ctypes.c_ushort),
                ("aborted", w.BOOL), ("names", w.LPVOID), ("title", w.LPCWSTR)]


def recycle(path):
    """Move to the recycle bin. Windows itself asks if the file would be lost for good instead."""
    source = ctypes.create_unicode_buffer(str(path) + "\0")
    job = FileOperation(None, 3, ctypes.cast(source, w.LPCWSTR), None, 0x40 | 0x10 | 0x4 | 0x400 | 0x4000)
    return ctypes.windll.shell32.SHFileOperationW(ctypes.byref(job)) == 0 and not job.aborted and not os.path.exists(path)


def power(action):
    if action == "lock":
        user.LockWorkStation()
    elif action == "sleep":
        ctypes.windll.powrprof.SetSuspendState(0, 0, 0)
    else:  # no /f and no delay: programs with unsaved work can still stop it
        subprocess.run(["shutdown", "/r" if action == "restart" else "/s", "/t", "0"], creationflags=0x08000000)


def box(window):
    """Visible rectangle of a window: left, top, right, bottom."""
    r = w.RECT()
    dwm.DwmGetWindowAttribute(w.HWND(window), 9, ctypes.byref(r), 16)
    return r.left, r.top, r.right, r.bottom


def owner(window):
    pid = w.DWORD()
    user.GetWindowThreadProcessId(w.HWND(window), ctypes.byref(pid))
    return pid.value


def click(window, x, y, kind="click"):
    """Real mouse click. False if something else covers that point."""
    user.WindowFromPoint.argtypes, user.WindowFromPoint.restype = (w.POINT,), w.HWND
    under = user.WindowFromPoint(w.POINT(x, y))
    if not under or owner(under) != owner(window) and user.GetAncestor(w.HWND(under), 2) != window:
        return False
    user.SetCursorPos(x, y)
    time.sleep(0.08)
    down, up = (8, 16) if kind == "right" else (2, 4)
    for _ in range(2 if kind == "double" else 1):
        user.mouse_event(down, 0, 0, 0, 0)
        time.sleep(0.03)
        user.mouse_event(up, 0, 0, 0, 0)
        time.sleep(0.05)
    return True


def scroll(window, down=True):
    left, top, right, bottom = box(window)
    user.SetCursorPos((left + right) // 2, (top + bottom) // 2)
    user.mouse_event.argtypes = (w.DWORD, w.DWORD, w.DWORD, ctypes.c_int, ctypes.c_size_t)
    for _ in range(5):
        user.mouse_event(0x800, 0, 0, -120 if down else 120, 0)
        time.sleep(0.03)


def wake_player(window):
    """Move the mouse over the video: players hide their buttons while it stays still."""
    left, top, right, bottom = box(window)
    for shift in (0, 25, 50):
        user.SetCursorPos((left + right) // 2 - 60 + shift, top + (bottom - top) * 2 // 5)
        user.mouse_event(1, 1, 0, 0, 0)
        time.sleep(0.05)
    time.sleep(0.25)
