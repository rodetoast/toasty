"""Focused help, editor and read-only split navigation tests."""

import unittest
from types import SimpleNamespace

import test_ui_refresh as fixtures
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QLineEdit, QStyle, QStyleOptionFrame
from split_dialog import AUTO_CUT_ROLE, OUTPUT_ROLE, SplitDialog
from split_engine import SplitResult
from ui_feedback import RulesDialog
from ui_workspace import DictionaryDialog


def sample_split(parent=None):
    dialog = SplitDialog(parent, ['Training.aseprite'], 'unused', auto_inspect=False)
    tags = [dict(name='Detail', first=2, last=3), dict(name='Opening', first=1, last=4)]
    tags.extend(dict(name=f'Action_{n:02}', first=n, last=n) for n in range(5, 57))
    dialog.worker = SimpleNamespace(inspect_only=True)
    dialog._receive_result(0, SplitResult('ready', dialog.files[0], details=dict(
        tags=tags, bytes=123456, frame_count=56, tag_count=len(tags), max_outputs=53)))
    dialog._finished()
    return dialog


class WindowsUiTests(unittest.TestCase):
    setUp = fixtures.RefreshTests.setUp
    tearDown = fixtures.RefreshTests.tearDown

    def test_help_reuses_window_and_resizes_back_to_home(self):
        dialog = RulesDialog(self.window)
        self.addCleanup(dialog.close)
        dialog.show()
        QTest.qWait(25)
        home = dialog.size()
        area = dialog.screen().availableGeometry()
        self.assertEqual(home.width(), min(440, area.width() - 40))
        self.assertEqual(home.height(), min(340, area.height() - 60))
        for index, action in enumerate(dialog.topic_buttons):
            with self.subTest(topic=index):
                action.click()
                QTest.qWait(10)
                self.assertEqual(dialog.pages.currentIndex(), 1)
                width, height = dialog.TOPIC_SIZES[index]
                self.assertEqual(dialog.width(), min(width, area.width() - 40))
                self.assertEqual(dialog.height(), min(height, area.height() - 60))
                self.assertTrue(area.contains(dialog.frameGeometry()))
                self.assertTrue(dialog.close_button.isVisible())
                dialog.back_button.click()
                self.assertEqual(dialog.size(), home)
                self.assertEqual(dialog.pages.currentIndex(), 0)

    def test_both_columns_fit_editor_text_and_commit_in_both_tables(self):
        self.window.show()
        self.window.toggle_replace()
        dictionary = DictionaryDialog(self.window, self.window.custom_dict)
        self.addCleanup(dictionary.close)
        dictionary.tabs.setCurrentIndex(1)
        dictionary.add_rule('Sample', 'Example')
        for table, owner in ((self.window.replace_table, self.window), (dictionary.rules, dictionary)):
            owner.show()
            for col in range(2):
                with self.subTest(table=table.horizontalHeaderItem(0).text(), column=col):
                    item = table.item(0, col)
                    table.scrollToItem(item)
                    table.setCurrentItem(item)
                    table.editItem(item)
                    QTest.qWait(20)
                    editor = next(line for line in table.findChildren(QLineEdit) if line.isVisible())
                    option = QStyleOptionFrame()
                    option.initFrom(editor)
                    content = editor.style().subElementRect(QStyle.SubElement.SE_LineEditContents, option, editor)
                    self.assertGreaterEqual(content.height(), editor.fontMetrics().height() + 2)
                    self.assertTrue(table.visualItemRect(item).contains(editor.geometry()))
                    editor.setText('Dropping' if col == 0 else 'Flying')
                    QTest.keyClick(editor, Qt.Key.Key_Return)
                    QTest.qWait(15)
                    self.assertEqual(item.text(), 'Dropping' if col == 0 else 'Flying')

    def test_auto_can_scroll_and_select_without_editing_manual_boundary(self):
        dialog = sample_split()
        self.addCleanup(dialog.close)
        dialog.show()
        QTest.qWait(20)
        table = dialog.tag_table
        self.assertTrue(table.isEnabled())
        table.setCurrentCell(1, 0)
        QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton,
                         pos=table.visualItemRect(table.currentItem()).center())
        QTest.keyClick(table, Qt.Key.Key_Space)
        self.assertEqual(dialog.boundaries(), [])
        self.assertFalse(table.currentItem().flags() & Qt.ItemFlag.ItemIsUserCheckable)
        QTest.keyClick(table, Qt.Key.Key_End, Qt.KeyboardModifier.ControlModifier)
        self.assertGreater(table.verticalScrollBar().value(), 0)
        self.assertEqual(table.currentRow(), table.rowCount() - 1)
        dialog.manual_radio.click()
        table.item(1, 0).setCheckState(Qt.CheckState.Checked)
        dialog.auto_radio.click()
        dialog.manual_radio.click()
        self.assertEqual(dialog.boundaries(), [2])

    def test_auto_marks_only_planned_safe_cuts_and_clears_invalid_plan(self):
        dialog = sample_split()
        self.addCleanup(dialog.close)
        dialog.output_count.setValue(3)
        table = dialog.tag_table
        cuts = [table.item(row, 4) for row in range(table.rowCount())
                if table.item(row, 0).data(AUTO_CUT_ROLE)]
        self.assertEqual([int(cell.text()) for cell in cuts],
                         [last for _, last in dialog.frame_bar.ranges[:-1]])
        self.assertEqual({table.item(row, 0).data(OUTPUT_ROLE) for row in range(table.rowCount())}, {1, 2, 3})
        self.assertEqual(table.item(0, 0).data(OUTPUT_ROLE), table.item(1, 0).data(OUTPUT_ROLE))
        self.assertFalse(table.item(0, 0).data(AUTO_CUT_ROLE))
        dialog.output_count.setValue(54)
        self.assertEqual(dialog.frame_bar.ranges, [])
        self.assertTrue(all(table.item(row, 0).data(OUTPUT_ROLE) is None for row in range(table.rowCount())))
