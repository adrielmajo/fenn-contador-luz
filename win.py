"""Small Win32 helpers (ctypes only) shared by the Vice Desk Fenn plugins."""
import ctypes
import os
import time
from ctypes import wintypes as W

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32")
dwmapi = ctypes.WinDLL("dwmapi")

HWND = W.HWND
user32.GetForegroundWindow.restype = HWND
user32.GetWindowTextLengthW.argtypes = [HWND]
user32.GetWindowTextW.argtypes = [HWND, W.LPWSTR, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [HWND, ctypes.POINTER(W.DWORD)]
user32.IsWindowVisible.argtypes = [HWND]
user32.IsWindow.argtypes = [HWND]
user32.IsIconic.argtypes = [HWND]
user32.GetWindow.argtypes = [HWND, ctypes.c_uint]
user32.GetWindow.restype = HWND
user32.GetWindowLongW.argtypes = [HWND, ctypes.c_int]
user32.GetClassNameW.argtypes = [HWND, W.LPWSTR, ctypes.c_int]
user32.PostMessageW.argtypes = [HWND, ctypes.c_uint, W.WPARAM, W.LPARAM]
user32.ShowWindow.argtypes = [HWND, ctypes.c_int]
user32.SetForegroundWindow.argtypes = [HWND]
user32.OpenClipboard.argtypes = [HWND]
user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
user32.SetClipboardData.restype = ctypes.c_void_p
kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
kernel32.OpenProcess.restype = W.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, ctypes.POINTER(W.DWORD)]
kernel32.CloseHandle.argtypes = [W.HANDLE]
dwmapi.DwmGetWindowAttribute.argtypes = [HWND, W.DWORD, ctypes.c_void_p, W.DWORD]

WNDENUMPROC = ctypes.WINFUNCTYPE(W.BOOL, HWND, W.LPARAM)
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x80
GW_OWNER = 4
WM_CLOSE = 0x10

# Shell / helper windows that are not "apps" for these plugins.
SHELL = {"fenn", "fenn-widgets", "explorer", "searchhost", "shellexperiencehost",
         "startmenuexperiencehost", "lockapp", "textinputhost", "applicationframehost",
         "systemsettings", "shellhost", "screenclippinghost", "snippingtool"}


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def idle_seconds():
    li = LASTINPUTINFO(ctypes.sizeof(LASTINPUTINFO), 0)
    if not user32.GetLastInputInfo(ctypes.byref(li)):
        return 0.0
    return max(0, (kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0


def title(h):
    n = user32.GetWindowTextLengthW(h)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(h, buf, n + 1)
    return buf.value


def class_name(h):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(h, buf, 256)
    return buf.value


def pid_of(h):
    pid = W.DWORD()
    user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    return pid.value


_exe_cache = {}


def exe_of(pid):
    """Full exe path of a process ('' if it can't be read)."""
    if pid in _exe_cache:
        return _exe_cache[pid]
    path = ""
    hp = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if hp:
        buf = ctypes.create_unicode_buffer(1024)
        size = W.DWORD(1024)
        if kernel32.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(size)):
            path = buf.value
        kernel32.CloseHandle(hp)
    if len(_exe_cache) > 2000:
        _exe_cache.clear()
    _exe_cache[pid] = path
    return path


def app_name(exe):
    return os.path.splitext(os.path.basename(exe))[0] if exe else ""


def foreground():
    """(hwnd, pid, exe, app, title) of the active window, or None."""
    h = user32.GetForegroundWindow()
    if not h:
        return None
    pid = pid_of(h)
    exe = exe_of(pid)
    return h, pid, exe, app_name(exe), title(h)


def is_cloaked(h):
    v = ctypes.c_int(0)
    dwmapi.DwmGetWindowAttribute(h, 14, ctypes.byref(v), ctypes.sizeof(v))  # DWMWA_CLOAKED
    return v.value != 0


def app_windows():
    """Visible top-level app windows in z-order (top first):
    [{hwnd, pid, exe, app, title, min}]."""
    out = []

    def cb(h, _):
        try:
            if not user32.IsWindowVisible(h) or user32.GetWindow(h, GW_OWNER):
                return True
            if user32.GetWindowLongW(h, GWL_EXSTYLE) & WS_EX_TOOLWINDOW or is_cloaked(h):
                return True
            t = title(h)
            if not t or class_name(h) in ("Progman", "WorkerW", "Shell_TrayWnd"):
                return True
            pid = pid_of(h)
            exe = exe_of(pid)
            name = app_name(exe)
            if not name or name.lower() in SHELL and not (name.lower() == "explorer" and
                                                          class_name(h) == "CabinetWClass"):
                return True
            out.append({"hwnd": int(h), "pid": pid, "exe": exe, "app": name, "title": t,
                        "min": bool(user32.IsIconic(h))})
        except Exception:
            pass
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return out


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", W.DWORD), ("rcMonitor", W.RECT), ("rcWork", W.RECT), ("dwFlags", W.DWORD)]


user32.MonitorFromWindow.argtypes = [HWND, W.DWORD]
user32.MonitorFromWindow.restype = W.HMONITOR
user32.GetMonitorInfoW.argtypes = [W.HMONITOR, ctypes.POINTER(MONITORINFO)]
user32.GetWindowRect.argtypes = [HWND, ctypes.POINTER(W.RECT)]


def fullscreen_foreground():
    """True when the active window covers its whole monitor (a game or a video)."""
    h = user32.GetForegroundWindow()
    if not h or class_name(h) in ("Progman", "WorkerW"):
        return False
    r = W.RECT()
    user32.GetWindowRect(h, ctypes.byref(r))
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(user32.MonitorFromWindow(h, 2), ctypes.byref(mi)):
        return False
    m = mi.rcMonitor
    return r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom


def bring_to_front(hwnd):
    h = HWND(hwnd)
    if not user32.IsWindow(h):
        return False
    if user32.IsIconic(h):
        user32.ShowWindow(h, 9)  # SW_RESTORE
    # Windows only lets the foreground app hand focus over; a tap of Alt unlocks it.
    user32.keybd_event(0x12, 0, 0, 0)
    user32.keybd_event(0x12, 0, 2, 0)
    return bool(user32.SetForegroundWindow(h))


def close_window(hwnd):
    user32.PostMessageW(HWND(hwnd), WM_CLOSE, 0, 0)


def window_alive(hwnd):
    return bool(user32.IsWindow(HWND(hwnd)))


def set_clipboard_text(text):
    data = (text or "").encode("utf-16-le") + b"\0\0"
    for _ in range(20):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        user32.EmptyClipboard()
        h = kernel32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
        p = kernel32.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        kernel32.GlobalUnlock(h)
        user32.SetClipboardData(13, h)  # CF_UNICODETEXT
        return True
    finally:
        user32.CloseClipboard()


def clipboard_seq():
    return user32.GetClipboardSequenceNumber()


def clipboard_has_image():
    return bool(user32.IsClipboardFormatAvailable(8) or user32.IsClipboardFormatAvailable(2))


class SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [("hwnd", HWND), ("wFunc", ctypes.c_uint), ("pFrom", W.LPCWSTR),
                ("pTo", W.LPCWSTR), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", W.BOOL),
                ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", W.LPCWSTR)]


def recycle(paths):
    """Sends files to the Recycle Bin (undoable). True on success."""
    if not paths:
        return True
    op = SHFILEOPSTRUCTW()
    op.wFunc = 3  # FO_DELETE
    op.pFrom = "\0".join(os.path.abspath(p) for p in paths) + "\0"
    op.fFlags = 0x0040 | 0x0010 | 0x0400 | 0x0004  # ALLOWUNDO|NOCONFIRMATION|NOERRORUI|SILENT
    return shell32.SHFileOperationW(ctypes.byref(op)) == 0


def downloads_dir():
    """The real Downloads folder (it may have been moved)."""
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                           r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
        v, _ = winreg.QueryValueEx(k, "{374DE290-123F-4565-9164-39C4925E467B}")
        v = os.path.expandvars(v)
        if os.path.isdir(v):
            return v
    except OSError:
        pass
    return os.path.join(os.path.expanduser("~"), "Downloads")


def ago(seconds):
    s = int(max(0, seconds))
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min"
    if s < 86400:
        h, m = divmod(s // 60, 60)
        return f"{h} h {m:02d}" if m else f"{h} h"
    return f"{s // 86400} d"


DEC = ","   # decimal mark; i18n sets "." for English


def size_txt(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f} {u}" if u in ("B", "KB") else f"{n:.1f} {u}".replace(".", DEC)
        n /= 1024
