"""Capture actual Qt review choices and lexicon using synthetic data only."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
import main as m
from ui_workspace import DictionaryDialog


def capture(output):
    app = QApplication([])
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='att_review_ui_') as tmp, patch.multiple(
            m, SETTINGS_FILE_PATH=str(Path(tmp)/'settings.json'), DICT_FILE_PATH=str(Path(tmp)/'dictionary.json'),
            LOG_FILE_PATH=str(Path(tmp)/'error.log')):
        window = m.MainWindow()
        dialog = m.ReportDialog(window,{'C:/Example/Training.aseprite':[
            dict(name=name,repeats=0) for name in ('Backt','Mutantl','Deactive','Colorchange__Idle(Loop)',
                                                   'Ultskill','npc_02a_hp001','XYZ','Atack_End','Deactive_End')]},m.load_dictionary())

        def save(widget,name,size):
            widget.resize(*size)
            widget.show()
            QTest.qWait(35)
            assert widget.grab().save(str(output/f'{name}.png'))

        def choose(name,value):
            row = next(i for i,e in enumerate(dialog.entries) if e['old_name']==name)
            dialog.table.setCurrentCell(row,2)
            if value is not None:
                index = dialog.review_choice.findData(value)
                dialog.review_choice.setCurrentIndex(index)
                dialog.review_choice.activated.emit(index)

        choose('Deactive',None)
        save(dialog,'review-pending',(1080,755))
        choose('Deactive','Deactivate')
        choose('Colorchange__Idle(Loop)','')
        choose('Ultskill',None)
        dialog.review_skip.click()
        choose('Deactive',None)
        save(dialog,'review-decisions',(1080,755))
        save(dialog,'review-narrow',(700,675))
        dialog.close()
        dictionary = DictionaryDialog(window,m.load_dictionary())
        dictionary.tabs.setCurrentIndex(1)
        save(dictionary,'explicit-rules',(740,660))
        dictionary.close()
        window.close()
    app.processEvents()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    capture(parser.parse_args().output)
