"""Query DWM on owned native Qt windows; never controls existing applications."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ['QT_QPA_PLATFORM'] = 'windows'
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
import main as m
from split_dialog import SplitDialog
from ui_workspace import DictionaryDialog, SettingsDialog, IntroductionDialog
from ui_feedback import RulesDialog, SaveConfirmationDialog, BackupSettingsDialog


def main():
    if os.name != 'nt':
        raise RuntimeError('Windows is required')
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    get = ctypes.WinDLL('dwmapi').DwmGetWindowAttribute
    get.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    get.restype = ctypes.c_long
    with tempfile.TemporaryDirectory(prefix='atm_caption_') as temp, patch.multiple(
        m, SETTINGS_FILE_PATH=str(Path(temp)/'settings.json'), DICT_FILE_PATH=str(Path(temp)/'dictionary.json'),
        LOG_FILE_PATH=str(Path(temp)/'error.log')):
        window = m.MainWindow()
        windows = [('main',window), ('report',m.ReportDialog(window,{},m.DEFAULT_DICTIONARY)),
                   ('split',SplitDialog(window,[],'unused',auto_inspect=False)),
                   ('dictionary',DictionaryDialog(window,m.DEFAULT_DICTIONARY)),
                   ('settings',SettingsDialog(window)), ('introduction',IntroductionDialog(window)),
                   ('rules',RulesDialog(window)), ('save_confirmation',SaveConfirmationDialog(window,{})),
                   ('backup_settings',BackupSettingsDialog(window))]
        result = {}
        user32 = ctypes.WinDLL('user32')
        user32.SendMessageW.argtypes = [wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
        user32.SendMessageW.restype = ctypes.c_ssize_t
        for name, widget in windows:
            widget.show()
            app.processEvents()
            value = ctypes.c_int()
            code = get(int(widget.winId()),20,ctypes.byref(value),ctypes.sizeof(value))
            result[name] = dict(applied=bool(widget.property('_dark_caption_supported')),
                                query_hresult=code,dark=value.value,
                                qt_icon=not widget.windowIcon().isNull(),
                                native_big_icon=bool(user32.SendMessageW(int(widget.winId()),0x7F,1,0)),
                                native_small_icon=bool(user32.SendMessageW(int(widget.winId()),0x7F,0,0)))
            widget.close()
        QTimer.singleShot(0,app.quit)
        app.exec()
        print(json.dumps(dict(windows_build=sys.getwindowsversion().build,windows=result),indent=2))
        assert all(v['applied'] and v['query_hresult']==0 and v['dark']==1 for v in result.values())
        assert all(v['qt_icon'] and v['native_big_icon'] and v['native_small_icon'] for v in result.values())


if __name__=='__main__':
    main()
