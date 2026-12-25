"""Vera's icon next to the clock, and her own name on the taskbar instead of "Python"."""
import ctypes
import threading
from ctypes import wintypes as w

user, shell, kernel = ctypes.WinDLL("user32"), ctypes.WinDLL("shell32"), ctypes.WinDLL("kernel32")
LRESULT = ctypes.c_ssize_t
PROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
CLICK = 0x8001  # our own message: something happened to the icon
OPEN, TALK, QUIT, KEYS = 1, 2, 3, 4  # KEYS: Ctrl+Shift+Space pressed in any program
MENU = ((OPEN, "Открыть Тортиллу"), (TALK, "Говорить (Ctrl+Shift+Пробел)"), (0, None), (QUIT, "Выход"))


class GUID(ctypes.Structure):
    _fields_ = [("a", w.DWORD), ("b", w.WORD), ("c", w.WORD), ("d", ctypes.c_ubyte * 8)]

    def __init__(self, text):
        super().__init__()
        ctypes.oledll.ole32.CLSIDFromString("{" + text + "}", ctypes.byref(self))


class IconData(ctypes.Structure):
    _fields_ = [("cbSize", w.DWORD), ("hWnd", w.HWND), ("uID", w.UINT), ("uFlags", w.UINT), ("uCallbackMessage", w.UINT),
                ("hIcon", w.HICON), ("szTip", w.WCHAR * 128), ("dwState", w.DWORD), ("dwStateMask", w.DWORD),
                ("szInfo", w.WCHAR * 256), ("uVersion", w.UINT), ("szInfoTitle", w.WCHAR * 64), ("dwInfoFlags", w.DWORD),
                ("guidItem", ctypes.c_ubyte * 16), ("hBalloonIcon", w.HICON)]


class WindowClass(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("proc", PROC), ("a", ctypes.c_int), ("b", ctypes.c_int), ("instance", w.HINSTANCE),
                ("icon", w.HICON), ("cursor", w.HANDLE), ("brush", w.HBRUSH), ("menu", w.LPCWSTR), ("name", w.LPCWSTR)]


user.DefWindowProcW.argtypes, user.DefWindowProcW.restype = (w.HWND, w.UINT, w.WPARAM, w.LPARAM), LRESULT
user.CreateWindowExW.argtypes = (w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, *[ctypes.c_int] * 4, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID)
user.CreateWindowExW.restype = w.HWND
user.LoadImageW.argtypes, user.LoadImageW.restype = (w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT), w.HANDLE
user.CreatePopupMenu.restype = w.HMENU
user.AppendMenuW.argtypes = (w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR)
user.TrackPopupMenu.argtypes = (w.HMENU, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID)
user.DestroyMenu.argtypes = (w.HMENU,)
user.SetForegroundWindow.argtypes = (w.HWND,)
user.RegisterHotKey.argtypes = (w.HWND, ctypes.c_int, w.UINT, w.UINT)
user.PostMessageW.argtypes = (w.HWND, w.UINT, w.WPARAM, w.LPARAM)
kernel.GetModuleHandleW.argtypes, kernel.GetModuleHandleW.restype = (w.LPCWSTR,), w.HMODULE
shell.Shell_NotifyIconW.argtypes = (w.DWORD, ctypes.POINTER(IconData))


class Tray:
    """choose(OPEN | TALK | QUIT) is called from the icon's own thread."""

    def __init__(self, icon, tip, choose):
        self.icon, self.tip, self.choose = str(icon), tip, choose
        self.ready = threading.Event()
        threading.Thread(target=self.loop, daemon=True).start()
        self.ready.wait(3)

    def loop(self):
        self.restarted = user.RegisterWindowMessageW("TaskbarCreated")  # Explorer was restarted: put the icon back
        self.proc = PROC(self.message)  # keep a reference, Windows does not
        instance = kernel.GetModuleHandleW(None)
        user.RegisterClassW(ctypes.byref(WindowClass(proc=self.proc, instance=instance, name="VeraTray")))
        self.window = user.CreateWindowExW(0, "VeraTray", "Тортилла", 0, 0, 0, 0, 0, None, None, instance, None)
        size = user.GetSystemMetrics(49)
        self.data = IconData(cbSize=ctypes.sizeof(IconData), hWnd=self.window, uID=1, uFlags=1 | 2 | 4, uCallbackMessage=CLICK,
                             hIcon=user.LoadImageW(None, self.icon, 1, size, size, 0x10), szTip=self.tip)
        shell.Shell_NotifyIconW(0, ctypes.byref(self.data))
        if not user.RegisterHotKey(self.window, 1, 0x4000 | 2 | 4, 0x20):
            print("Ctrl+Shift+Space is taken by another program", flush=True)
        self.ready.set()
        msg = w.MSG()
        while user.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user.TranslateMessage(ctypes.byref(msg))
            user.DispatchMessageW(ctypes.byref(msg))

    def message(self, window, message, wparam, lparam):
        if message == CLICK and lparam == 0x0202:  # left button
            self.choose(OPEN)
        elif message == CLICK and lparam == 0x0205:  # right button
            self.menu()
        elif message == 0x0312:
            self.choose(KEYS)
        elif message == self.restarted:
            shell.Shell_NotifyIconW(0, ctypes.byref(self.data))
        return user.DefWindowProcW(window, message, wparam, lparam)

    def menu(self):
        menu, at = user.CreatePopupMenu(), w.POINT()
        for number, text in MENU:
            user.AppendMenuW(menu, 0 if text else 0x800, number, text)
        user.SetMenuDefaultItem(w.HMENU(menu), OPEN, 0)
        user.GetCursorPos(ctypes.byref(at))
        user.SetForegroundWindow(self.window)  # otherwise the menu stays open after a click elsewhere
        chosen = user.TrackPopupMenu(menu, 0x100 | 0x20, at.x, at.y, 0, self.window, None)
        user.PostMessageW(self.window, 0, 0, 0)
        user.DestroyMenu(menu)
        if chosen:
            self.choose(chosen)

    def remove(self):
        shell.Shell_NotifyIconW(2, ctypes.byref(self.data))


class Key(ctypes.Structure):
    _fields_ = [("group", GUID), ("number", w.DWORD)]


class Text(ctypes.Structure):  # PROPVARIANT with a string
    _fields_ = [("type", ctypes.c_ushort), ("pad", ctypes.c_ushort * 3), ("text", w.LPCWSTR), ("rest", ctypes.c_void_p)]


def short_path(path):
    """The 8.3 form: Windows refuses taskbar commands longer than about 260 characters."""
    out = ctypes.create_unicode_buffer(300)
    return out.value if 0 < kernel.GetShortPathNameW(str(path), out, 300) < 300 else str(path)


def name_window(window, name, icon, command):
    """Name, icon and start command for the taskbar button, also when it is pinned."""
    store = ctypes.c_void_p()
    ctypes.oledll.shell32.SHGetPropertyStoreForWindow(w.HWND(window), ctypes.byref(GUID("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")),
                                                      ctypes.byref(store))
    table = ctypes.cast(ctypes.cast(store, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    put = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, ctypes.POINTER(Key), ctypes.POINTER(Text))(table[6])
    release = ctypes.WINFUNCTYPE(w.ULONG, ctypes.c_void_p)(table[2])
    group = GUID("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3")
    # the identifier goes last: it makes Windows read the others
    for number, text in ((2, command), (3, f"{icon},0"), (4, name), (5, "Tortilla.Assistant")):
        put(store, ctypes.byref(Key(group, number)), ctypes.byref(Text(type=31, text=text)))
    release(store)
