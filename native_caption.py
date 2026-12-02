"""Best-effort native DWM caption colors; no frameless windows or OS changes."""
import ctypes
import os
import sys
import weakref
from PyQt6.QtCore import QObject, QEvent, QTimer
from PyQt6.QtWidgets import QApplication, QMainWindow, QDialog


SOURCE_TASKBAR_ID = "SouthpawGames.AsepriteTagTools.Source"


def set_source_taskbar_identity():
    # Leave the packaged app and its existing launcher shortcuts in their current group.
    if os.name != 'nt' or getattr(sys, 'frozen', False):
        return False
    try:
        setter = ctypes.WinDLL('shell32').SetCurrentProcessExplicitAppUserModelID
        setter.argtypes = [ctypes.c_wchar_p]
        setter.restype = ctypes.c_long
        return setter(SOURCE_TASKBAR_ID) == 0
    except (OSError, AttributeError):
        return False


def set_dark_caption_handle(handle, setter=None):
    try:
        if setter is None:
            if os.name != 'nt':
                return False
            from ctypes import wintypes
            setter = ctypes.WinDLL('dwmapi').DwmSetWindowAttribute
            setter.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
            setter.restype = ctypes.c_long
        enabled = ctypes.c_int(1)
        success = any(setter(handle, attr, ctypes.byref(enabled), ctypes.sizeof(enabled)) == 0 for attr in (20, 19))
        if success:
            for attr, value in ((35, 0x00221815), (36, 0x00FFF3F5)):
                color = ctypes.c_uint(value)
                setter(handle, attr, ctypes.byref(color), ctypes.sizeof(color))
        return success
    except (OSError, AttributeError, ValueError):
        return False


class CaptionFilter(QObject):
    def eventFilter(self, widget, event):
        if event.type() in (QEvent.Type.Show, QEvent.Type.WinIdChange) and isinstance(widget, (QMainWindow, QDialog)):
            if QApplication.platformName() != 'offscreen' and not widget.property('_caption_pending'):
                widget.setProperty('_caption_pending', True)
                QTimer.singleShot(0, lambda ref=weakref.ref(widget): self.apply_pending(ref))
        return False

    def apply_pending(self, reference):
        widget = reference()
        if widget is None:
            return
        try:
            widget.setProperty('_dark_caption_supported', set_dark_caption_handle(int(widget.winId())))
            widget.setProperty('_caption_pending', False)
        except RuntimeError:
            pass  # The native window may have been deleted before the queued call.


def install_caption_theme(app):
    if app.platformName() == 'offscreen':
        return
    if not hasattr(app, '_caption_filter'):
        app._caption_filter = CaptionFilter(app)
        app.installEventFilter(app._caption_filter)
        app.aboutToQuit.connect(lambda: app.removeEventFilter(app._caption_filter))
