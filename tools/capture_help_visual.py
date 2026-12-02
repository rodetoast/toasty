"""Capture real Qt help/intro with isolated data; never reads Aseprite resources."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication, QScrollArea
from PyQt6.QtTest import QTest
from PyQt6.QtGui import QImage, QPainter, QColor
import main as m
from ui_feedback import RulesDialog
from ui_workspace import IntroductionDialog


def capture(output, revision):
    app = QApplication.instance() or QApplication([])
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='atm_help_') as temp, patch.multiple(m,
            SETTINGS_FILE_PATH=str(Path(temp)/'settings.json'),DICT_FILE_PATH=str(Path(temp)/'dict.json'),
            LOG_FILE_PATH=str(Path(temp)/'error.log')):
        window = m.MainWindow()
        def save(widget,name):
            QTest.qWait(35)
            if not widget.grab().save(str(output/f'{name}.png')):
                raise RuntimeError('Qt capture failed')
            print(name,widget.width(),widget.height(),widget.devicePixelRatioF())
        help = RulesDialog(window, topic=0)
        help.resize(760,900)
        help.show()
        save(help,'rules-top')
        bar = help.scroll.verticalScrollBar()
        bar.setValue(round(bar.maximum() * .48))
        save(help,'rules-selection')
        bar.setValue(bar.maximum())
        save(help,'rules-bottom')
        help.details.toggle.setChecked(True)
        QTest.qWait(10)
        bar.setValue(bar.maximum())
        save(help,'rules-technical')
        help.details.toggle.setChecked(False)
        help.resize(380,560)
        bar.setValue(0)
        save(help,'rules-narrow')
        help.reject()
        intro = IntroductionDialog(window)
        intro.resize(640,760)
        intro.show()
        save(intro,'introduction-top')
        intro.findChild(QScrollArea).verticalScrollBar().setValue(10000)
        save(intro,'introduction-purposes')
        intro.reject()
        window.close()
        if output.name == '100':
            for index,names in enumerate((('rules-top','rules-bottom'),('introduction-purposes','rules-narrow')),1):
                images = [QImage(str(output/f'{name}.png')) for name in names]
                page = QImage(max(im.width() for im in images),45+sum(im.height()+35 for im in images),QImage.Format.Format_ARGB32)
                page.fill(QColor('#151822'))
                painter=QPainter(page)
                painter.setFont(app.font())
                painter.setPen(QColor('#F5F3FF'))
                painter.drawText(12,25,f'Aseprite Tag Tools v0.4.0 | {revision} | Qt 100%')
                y=45
                for name,image in zip(names,images):
                    painter.drawText(12,y+18,name)
                    painter.drawImage(0,y+30,image)
                    y += image.height()+35
                painter.end()
                page.save(str(output.parent/f'review-sheet-{index}.png'))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--revision',default='development')
    args=parser.parse_args()
    capture(args.output,args.revision)
