"""Scoped QFileDialog navigation, translations and selection contracts."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_ui_refresh as fixtures
from PyQt6.QtCore import QCoreApplication, QEvent, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QFileDialog, QLabel, QToolButton

import ui_file_dialogs as picker
import main


class FileDialogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="att_file_dialog_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.folder = self.root / "sub"
        self.folder.mkdir()
        for name in ("sample.aseprite", "another.ase", "aseprite.exe"):
            (self.folder / name).touch()

    def dialog(self, mode, *, start=None, name_filter=""):
        dialog = picker.create_file_dialog(None, "파일 선택", mode, start=str(start or self.folder),
                                           name_filter=name_filter)
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_toolbar_has_bright_accessible_icons_and_native_navigation(self):
        dialog = self.dialog(QFileDialog.FileMode.ExistingFiles)
        dialog.show()
        self.addCleanup(dialog.close)
        QTest.qWait(20)
        self.assertTrue(dialog.testOption(QFileDialog.Option.DontUseNativeDialog))
        buttons = {name: dialog.findChild(QToolButton, name) for name in picker.NAVIGATION}
        for name, button in buttons.items():
            self.assertIsNotNone(button, name)
            self.assertEqual((button.width(), button.iconSize().width()), (34, 22), name)
            self.assertEqual(button.accessibleName(), picker.NAVIGATION[name][1])
            active = button.icon().pixmap(button.iconSize(), QIcon.Mode.Normal).toImage()
            disabled = button.icon().pixmap(button.iconSize(), QIcon.Mode.Disabled).toImage()
            self.assertNotEqual(active, disabled)
            self.assertFalse(button.icon().isNull())
        self.assertFalse(buttons["forwardButton"].isEnabled())
        buttons["toParentButton"].click()
        self.assertEqual(Path(dialog.directory().absolutePath()), self.root)
        buttons["backButton"].click()
        self.assertEqual(Path(dialog.directory().absolutePath()), self.folder)
        buttons["forwardButton"].click()
        self.assertEqual(Path(dialog.directory().absolutePath()), self.root)
        buttons["detailModeButton"].click()
        self.assertEqual(dialog.viewMode(), QFileDialog.ViewMode.Detail)
        buttons["listModeButton"].click()
        self.assertEqual(dialog.viewMode(), QFileDialog.ViewMode.List)
        if fixtures.APP.platformName() == "windows":
            QTest.qWait(30)
            self.assertTrue(dialog.property("_dark_caption_supported"))

    def test_korean_widgets_are_scoped_to_file_dialog_lifetime(self):
        original = QCoreApplication.translate("QFileDialog", "File &name:")
        with picker.korean_qt_dialog():
            dialog = self.dialog(QFileDialog.FileMode.ExistingFile)
            self.assertTrue(any("파일" in x.text() for x in dialog.findChildren(QLabel)))
        self.assertEqual(QCoreApplication.translate("QFileDialog", "File &name:"), original)

    def test_korean_labels_survive_visible_modal_and_language_change(self):
        create = picker.create_file_dialog
        entries = (
            ("files", lambda: picker.select_work_files(None), []),
            ("folder", lambda: picker.select_folder(None, "작업 폴더 추가"), ""),
            ("backup", lambda: picker.select_folder(None, "고정 백업 폴더", str(self.folder)), ""),
            ("aseprite", lambda: picker.select_aseprite(None, str(self.folder / "aseprite.exe")), ""),
        )
        expected = (True, "찾는 위치(&L):", "파일 형식(&T):", True)
        for entry, select, cancelled in entries:
            with self.subTest(entry=entry):
                observed = []

                def capture(dialog):
                    look = dialog.findChild(QLabel, "lookInLabel")
                    kind = dialog.findChild(QLabel, "fileTypeLabel")
                    return (dialog.isVisible(), look.text(), kind.text(), look.buddy() is not None)

                def create_and_observe(*args, **kwargs):
                    dialog = create(*args, **kwargs)

                    def sample_visible_dialog():
                        try:
                            observed.append(capture(dialog))
                            QCoreApplication.sendEvent(dialog, QEvent(QEvent.Type.LanguageChange))
                            observed.append(capture(dialog))
                        finally:
                            dialog.reject()

                    # Inspect the real modal event loop, without delaying the product UI.
                    QTimer.singleShot(0, sample_visible_dialog)
                    return dialog

                with patch.object(picker, "create_file_dialog", side_effect=create_and_observe):
                    self.assertEqual(select(), cancelled)
                self.assertEqual(observed, [expected, expected])

    def test_entry_point_modes_and_cancel(self):
        with patch.object(picker, "_select", return_value=[]) as select:
            self.assertEqual(picker.select_work_files(None), [])
            self.assertEqual(select.call_args.args[2], QFileDialog.FileMode.ExistingFiles)
            self.assertEqual(picker.select_folder(None, "작업 폴더 추가"), "")
            self.assertEqual(select.call_args.args[2], QFileDialog.FileMode.Directory)
            self.assertEqual(picker.select_folder(None, "고정 백업 폴더", str(self.root)), "")
            self.assertEqual(select.call_args.kwargs["start"], str(self.root))
            self.assertEqual(picker.select_aseprite(None), "")
            self.assertEqual(select.call_args.args[2], QFileDialog.FileMode.ExistingFile)

    def test_application_picker_keeps_directory_filter_and_start_file(self):
        directory = self.dialog(QFileDialog.FileMode.Directory)
        self.assertTrue(directory.testOption(QFileDialog.Option.ShowDirsOnly))
        self.assertEqual(Path(directory.directory().absolutePath()), self.folder)
        exe = self.folder / "aseprite.exe"
        dialog = self.dialog(QFileDialog.FileMode.ExistingFile, start=exe, name_filter="실행 파일 (*.exe)")
        self.assertEqual(dialog.nameFilters(), ["실행 파일 (*.exe)"])
        self.assertEqual([Path(path) for path in dialog.selectedFiles()], [exe])


class FilePickerCancelTests(unittest.TestCase):
    setUp = fixtures.RefreshTests.setUp
    tearDown = fixtures.RefreshTests.tearDown

    def test_cancel_leaves_status_log_and_selection_unchanged(self):
        window = self.window
        window.set_work_status("기존 작업 상태")
        status = window.recent_status.text()
        log = window.log_box.toPlainText()
        with patch.object(main, "select_work_files", return_value=[]), patch.object(
                main, "collect_input_files") as collect:
            window.choose_files()
        collect.assert_not_called()
        self.assertEqual(window.recent_status.text(), status)
        self.assertEqual(window.log_box.toPlainText(), log)
        self.assertEqual(window.file_list.count(), 0)
