"""Capture representative Qt widgets with synthetic examples."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QLineEdit
from test_windows_ui_fixes import WindowsUiTests, sample_split
from ui_feedback import RulesDialog


def capture(output):
    output.mkdir(parents=True, exist_ok=True)
    case = WindowsUiTests()
    case.setUp()
    try:
        def save(widget, name):
            widget.show()
            QTest.qWait(45)
            assert widget.grab().save(str(output / f'{name}.png'))

        help_dialog = RulesDialog(case.window)
        save(help_dialog, 'help-topics')
        help_dialog.topic_buttons[0].click()
        save(help_dialog, 'help-expanded')
        help_dialog.close()

        window = case.window
        window.show()
        window.toggle_replace()
        table = window.replace_table
        table.item(0, 0).setText('Dropping')
        table.item(0, 1).setText('Flying')
        table.setCurrentCell(0, 1)
        table.editItem(table.currentItem())
        QTest.qWait(30)
        editor = next(line for line in table.findChildren(QLineEdit) if line.isVisible())
        editor.deselect()
        save(window.replace_panel, 'word-editor')

        split = sample_split(case.window)
        split.output_count.setValue(3)
        split.show()
        QTest.qWait(30)
        row = next(i for i in range(split.tag_table.rowCount())
                   if split.tag_table.item(i, 0).text() == '출력 1 · 경계')
        split.tag_table.scrollToItem(split.tag_table.item(row, 0),
                                     split.tag_table.ScrollHint.PositionAtCenter)
        save(split, 'auto-split-boundary')
        split.close()
    finally:
        case.tearDown()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    capture(parser.parse_args().output)
