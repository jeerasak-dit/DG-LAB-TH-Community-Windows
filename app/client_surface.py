"""Place the Windows device UI inside the Client's native content area."""

import ctypes
from ctypes import wintypes


class ClientSurface:
    def __init__(self, widget):
        self.widget = widget
        self.handle = int(widget.winId())
        self.parent = 0
        self.api = ctypes.WinDLL('user32', use_last_error=True)
        self.configure('GetParent', wintypes.HWND, wintypes.HWND)
        self.configure('IsWindow', wintypes.BOOL, wintypes.HWND)
        self.configure('SetParent', wintypes.HWND, wintypes.HWND, wintypes.HWND)
        self.configure('GetWindowLongW', wintypes.LONG, wintypes.HWND, ctypes.c_int)
        self.configure('SetWindowLongW', wintypes.LONG, wintypes.HWND, ctypes.c_int, wintypes.LONG)
        self.configure('ShowWindow', wintypes.BOOL, wintypes.HWND, ctypes.c_int)
        self.configure('SetWindowPos', wintypes.BOOL, wintypes.HWND, wintypes.HWND,
                       ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT)

    def configure(self, name, result, *arguments):
        method = getattr(self.api, name)
        method.argtypes = arguments
        method.restype = result

    @property
    def visible(self):
        return bool(self.api.GetWindowLongW(self.handle, -16) & 0x10000000)  # WS_VISIBLE

    def move(self, message):
        visible = bool(message['visible'])
        if not visible:
            if self.parent:
                self.api.ShowWindow(self.handle, 0)  # SW_HIDE
            return
        parent = int(message['parent'])
        if not self.api.IsWindow(parent):
            raise ValueError('Client host window is unavailable')
        is_new = self.parent != parent
        if is_new:
            style = self.api.GetWindowLongW(self.handle, -16)
            # Convert the frameless tool window to a native child of the Client.
            style = (style & ~0x80000000) | 0x46000000  # WS_CHILD | WS_CLIPSIBLINGS | WS_CLIPCHILDREN
            self.api.SetWindowLongW(self.handle, -16, style)
            extended = self.api.GetWindowLongW(self.handle, -20)
            self.api.SetWindowLongW(self.handle, -20, extended & ~0x00040080)  # no taskbar/tool-window style
            ctypes.set_last_error(0)
            self.api.SetParent(self.handle, parent)
            if self.api.GetParent(self.handle) != parent:
                raise ctypes.WinError(ctypes.get_last_error())
            self.parent = parent
        x, y, width, height = (int(message[key]) for key in ('x', 'y', 'width', 'height'))
        flags = 0x0210  # SWP_NOOWNERZORDER | SWP_NOACTIVATE
        if is_new:
            flags |= 0x0020  # SWP_FRAMECHANGED
        if not self.api.SetWindowPos(self.handle, None, x, y, width, height, flags):
            raise ctypes.WinError(ctypes.get_last_error())
        if is_new:
            self.widget.show()
        self.api.ShowWindow(self.handle, 8)  # SW_SHOWNA
