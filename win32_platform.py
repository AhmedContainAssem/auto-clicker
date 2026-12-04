"""
Win32 platform services: UAC elevation, non-activating overlay window styles,
and portable application/resource path resolution.
Pure Python standard library (ctypes, os, sys, subprocess).
"""

from collections import namedtuple
import ctypes
import os
import subprocess
import sys

# Win32 Window & Style Constants
GWL_EXSTYLE = -20
GWLP_WNDPROC = -4

WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000

WM_MOUSEACTIVATE = 0x0021
WM_NCDESTROY = 0x0082
MA_NOACTIVATE = 3

HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020

GA_ROOT = 2

# Retain WndProc references per HWND to prevent Python GC collection
_WNDPROC_CALLBACKS = {}

_WindowLongApi = namedtuple("_WindowLongApi", ("get_long", "set_long", "long_ptr_t"))


def get_app_dir(anchor_file: str) -> str:
    """Returns the writable directory containing the executable (frozen) or script."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(anchor_file))


def get_resource_path(filename: str, anchor_file: str) -> str:
    """Resolves a read-only asset next to the app or inside PyInstaller _MEIPASS."""
    app_path = os.path.join(get_app_dir(anchor_file), filename)
    if os.path.exists(app_path):
        return app_path
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = os.path.join(meipass, filename)
        if os.path.exists(bundled):
            return bundled
    return app_path


def is_admin() -> bool:
    """Returns True if the current process has Administrator privileges."""
    if sys.platform != "win32":
        return True
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (OSError, AttributeError):
        return False


def relaunch_as_admin(argv=None) -> bool:
    """
    Relaunches the current script or frozen executable with UAC elevation ('runas').
    Returns True if the elevated child process launched (caller should exit),
    or False if elevation was cancelled, failed, or already active.
    """
    if sys.platform != "win32" or is_admin():
        return False

    args = list(sys.argv[1:] if argv is None else argv)
    target = sys.executable
    if getattr(sys, "frozen", False):
        params = subprocess.list2cmdline(args)
    else:
        script_path = os.path.abspath(sys.argv[0])
        params = subprocess.list2cmdline([script_path, *args])

    try:
        # ShellExecuteW returns HINSTANCE > 32 on success
        rc = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", target, params, os.getcwd(), 1
        )
        return int(rc) > 32
    except (OSError, AttributeError, ValueError):
        return False


def _configure_win32_window_api(u32) -> _WindowLongApi:
    """Configures 32/64-bit safe argtypes/restypes for Win32 window subclassing APIs."""
    from ctypes import wintypes

    is_64 = sys.maxsize > 2**32
    long_ptr_t = ctypes.c_ssize_t

    get_wl = u32.GetWindowLongPtrW if is_64 and hasattr(u32, "GetWindowLongPtrW") else u32.GetWindowLongW
    set_wl = u32.SetWindowLongPtrW if is_64 and hasattr(u32, "SetWindowLongPtrW") else u32.SetWindowLongW

    get_wl.argtypes = [wintypes.HWND, ctypes.c_int]
    get_wl.restype = long_ptr_t

    set_wl.argtypes = [wintypes.HWND, ctypes.c_int, long_ptr_t]
    set_wl.restype = long_ptr_t

    u32.CallWindowProcW.argtypes = [long_ptr_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    u32.CallWindowProcW.restype = long_ptr_t

    u32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    u32.GetAncestor.restype = wintypes.HWND

    u32.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT
    ]
    u32.SetWindowPos.restype = wintypes.BOOL

    return _WindowLongApi(get_long=get_wl, set_long=set_wl, long_ptr_t=long_ptr_t)


def _install_no_activate_wndproc(u32, hwnd: int, wl_api: _WindowLongApi):
    """Subclasses an HWND so WM_MOUSEACTIVATE always returns MA_NOACTIVATE (3)."""
    from ctypes import wintypes

    if not hwnd or hwnd in _WNDPROC_CALLBACKS:
        return

    wndproc_type = ctypes.WINFUNCTYPE(
        wl_api.long_ptr_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    )

    orig_proc = wl_api.get_long(hwnd, GWLP_WNDPROC)
    if not orig_proc:
        return

    def _no_activate_proc(h, msg, wp, lp):
        if msg == WM_MOUSEACTIVATE:
            return MA_NOACTIVATE
        res = u32.CallWindowProcW(orig_proc, h, msg, wp, lp)
        if msg == WM_NCDESTROY:
            _WNDPROC_CALLBACKS.pop(hwnd, None)
        return res

    cb = wndproc_type(_no_activate_proc)
    _WNDPROC_CALLBACKS[hwnd] = cb
    cb_addr = ctypes.cast(cb, ctypes.c_void_p).value
    wl_api.set_long(hwnd, GWLP_WNDPROC, cb_addr)


def apply_no_activate(tk_window) -> bool:
    """
    Configures a Tkinter overlay window on Windows so clicking or dragging it
    never activates the window or steals foreground focus from games.
    """
    if sys.platform != "win32":
        return False

    try:
        tk_window.update_idletasks()
        u32 = ctypes.windll.user32
        wl_api = _configure_win32_window_api(u32)

        inner_hwnd = tk_window.winfo_id()
        root_hwnd = u32.GetAncestor(inner_hwnd, GA_ROOT) or inner_hwnd

        ex_style = wl_api.get_long(root_hwnd, GWL_EXSTYLE)
        new_style = ex_style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST
        if new_style != ex_style:
            wl_api.set_long(root_hwnd, GWL_EXSTYLE, new_style)

        # Tk's WmProc returns MA_ACTIVATE by default; override on both wrapper and inner HWNDs
        _install_no_activate_wndproc(u32, root_hwnd, wl_api)
        if inner_hwnd != root_hwnd:
            _install_no_activate_wndproc(u32, inner_hwnd, wl_api)

        u32.SetWindowPos(
            root_hwnd,
            HWND_TOPMOST,
            0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED,
        )
        return True
    except (OSError, AttributeError, RuntimeError):
        return False
