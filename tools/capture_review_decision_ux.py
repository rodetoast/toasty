"""Capture the compact workspace and review dialogue with synthetic data."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
import main as m
from ui_review_decision import DecisionDialog


def capture(output):
    app = QApplication([])
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='att_ux_') as tmp, patch.multiple(
            m, SETTINGS_FILE_PATH=str(Path(tmp)/'settings.json'), DICT_FILE_PATH=str(Path(tmp)/'dictionary.json'),
            LOG_FILE_PATH=str(Path(tmp)/'error.log')):
        def save(widget, name):
            widget.show()
            QTest.qWait(45)
            assert widget.grab().save(str(output/f'{name}.png'))

        window = m.MainWindow()
        window.resize(440,760)
        window.add_files([f'C:/Example/Animation/Training_{i:02}.aseprite' for i in range(18)])
        window.file_list.item(1).setSelected(True)
        save(window, 'compact-workspace')
        window.toggle_replace()
        window.toggle_log()
        save(window, 'compact-expanded')
        analysis = {'C:/Example/Training.aseprite': [
            dict(name=name,repeats=0) for name in (
                'Ultskill_(Loop)','Ultskill_End','Colorchange_Start','Deactive',
                'Atack_End','Atack_Ready','Ultskill_Dash','Attck','Attack','idle')]}
        report = m.ReportDialog(window, analysis, m.DEFAULT_DICTIONARY)
        report.resize(1120,760)
        def find(tag):
            return next(e for e in report.entries if e['old_name'] == tag)

        save(report, 'review-pending')
        popup = DecisionDialog(report, find('Ultskill_(Loop)'))
        popup.resize(540,570)
        popup.group.button(popup.choices.index('UltSkill')).click()
        popup.same.setChecked(True)
        save(popup,'name-popup')
        popup.reject()
        popup = DecisionDialog(report, find('Atack_End'))
        popup.resize(540,570)
        popup.group.button(popup.choices.index('')).click()
        save(popup,'spelling-popup')
        popup.reject()
        for name, term, choice in (
                ('Ultskill_(Loop)','ultskill','UltSkill'), ('Ultskill_End','ultskill','UltSkill'),
                ('Colorchange_Start','colorchange',''), ('Deactive','deactive','Deactivate'),
                ('Atack_End','fuzzy:atack',''), ('Atack_Ready','fuzzy:atack','Attack'),
                ('Ultskill_Dash','ultskill','skip')):
            report.commit_decision(find(name),term,choice)
        save(report,'review-resolved')
        report.resize(700,610)
        save(report,'review-narrow')
        report.close()
        window.close()
    app.processEvents()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    capture(parser.parse_args().output)
