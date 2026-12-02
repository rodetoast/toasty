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
from ui_review_decision import DecisionDialog
from native_caption import SOURCE_TASKBAR_ID, set_source_taskbar_identity


def main():
    if os.name != 'nt':
        raise RuntimeError('Windows is required')
    assert set_source_taskbar_identity()
    shell = ctypes.WinDLL('shell32')
    identity = ctypes.c_wchar_p()
    shell.GetCurrentProcessExplicitAppUserModelID.argtypes = [ctypes.POINTER(ctypes.c_wchar_p)]
    assert shell.GetCurrentProcessExplicitAppUserModelID(ctypes.byref(identity)) == 0
    actual_identity = identity.value
    ctypes.WinDLL('ole32').CoTaskMemFree(identity)
    assert actual_identity == SOURCE_TASKBAR_ID
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    get = ctypes.WinDLL('dwmapi').DwmGetWindowAttribute
    get.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    get.restype = ctypes.c_long
    with tempfile.TemporaryDirectory(prefix='atm_caption_') as temp, patch.multiple(
        m, SETTINGS_FILE_PATH=str(Path(temp)/'settings.json'), DICT_FILE_PATH=str(Path(temp)/'dictionary.json'),
        LOG_FILE_PATH=str(Path(temp)/'error.log')):
        window = m.MainWindow()
        report = m.ReportDialog(window,{'C:/Example/Training.aseprite':[
            dict(name='Deactive',repeats=0)]},m.DEFAULT_DICTIONARY)
        popup = DecisionDialog(report,report.entries[0])
        windows = [('main',window), ('report',report), ('decision',popup),
                   ('split',SplitDialog(window,[],'unused',auto_inspect=False)),
                   ('dictionary',DictionaryDialog(window,m.DEFAULT_DICTIONARY)),
                   ('settings',SettingsDialog(window)), ('introduction',IntroductionDialog(window)),
                   ('rules',RulesDialog(window)), ('save_confirmation',SaveConfirmationDialog(window,{})),
                   ('backup_settings',BackupSettingsDialog(window))]
        result = {}
        user32 = ctypes.WinDLL('user32')
        user32.SendMessageW.argtypes = [wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
        user32.SendMessageW.restype = ctypes.c_ssize_t
        user32.GetWindowTextW.argtypes = [wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
        user32.GetWindowRect.argtypes = [wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
        for name, widget in windows:
            widget.show()
            app.processEvents()
            value = ctypes.c_int()
            code = get(int(widget.winId()),20,ctypes.byref(value),ctypes.sizeof(value))
            caption = ctypes.create_unicode_buffer(300)
            user32.GetWindowTextW(int(widget.winId()),caption,len(caption))
            result[name] = dict(applied=bool(widget.property('_dark_caption_supported')),
                                caption=caption.value,
                                logical_size=[widget.width(),widget.height()],
                                query_hresult=code,dark=value.value,
                                qt_icon=not widget.windowIcon().isNull(),
                                native_big_icon=bool(user32.SendMessageW(int(widget.winId()),0x7F,1,0)),
                                native_small_icon=bool(user32.SendMessageW(int(widget.winId()),0x7F,0,0)))
            widget.close()
        window.add_files([f'C:/Examples/Sample-{i}.aseprite' for i in range(30)])
        window.resize(520, 510)
        window.show()
        app.processEvents()
        view = window.file_list.viewport()
        bar = window.file_list.verticalScrollBar()
        assert bar.isVisible()
        from PyQt6.QtCore import QPoint
        view_right = view.mapToGlobal(QPoint(view.width(),0)).x()
        bar_left = bar.mapToGlobal(QPoint()).x()
        assert view_right <= bar_left, (view_right,bar_left)
        window.close()
        QTimer.singleShot(0,app.quit)
        app.exec()
        print(json.dumps(dict(windows_build=sys.getwindowsversion().build,windows=result,
                              taskbar_id=actual_identity, viewport_right=view_right,
                              scrollbar_left=bar_left),indent=2,ensure_ascii=True))
        assert all(v['applied'] and v['query_hresult']==0 and v['dark']==1 for v in result.values())
        assert all(v['qt_icon'] and v['native_big_icon'] and v['native_small_icon'] for v in result.values())
        assert result['main']['caption'] == m.APP_RELEASE_NAME, result['main']['caption']
        assert result['main']['logical_size'][0] <= 440 and result['main']['logical_size'][1] <= 760
        assert result['report']['logical_size'][0] >= result['main']['logical_size'][0]


if __name__=='__main__':
    main()
