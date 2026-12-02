"""Natural-size icon and screen review sheets from existing approved resources."""
import argparse
from pathlib import Path
import sys
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QImage,QPainter,QColor
from PyQt6.QtWidgets import QApplication
from ui_theme import apply_theme,ASSETS


def create(folder, label):
    app = QApplication.instance() or QApplication([])
    apply_theme(app)
    icon = QImage(str(ASSETS/'product/launcher-icon.png'))
    sheet = QImage(760,390,QImage.Format.Format_ARGB32)
    sheet.fill(QColor('#151822'))
    painter = QPainter(sheet)
    painter.setFont(app.font())
    painter.setPen(QColor('#F5F3FF'))
    painter.drawText(16,25,'Aseprite Tag Tools | approved artwork, natural pixel sizes')
    for row,bg in enumerate(('#151822','#F5F3FF')):
        y = 45 + row*170
        painter.fillRect(QRect(0,y,760,165),QColor(bg))
        x = 18
        for size in (16,20,24,32,40,48,64,128):
            preview = icon.scaled(size,size,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
            painter.drawImage(x,y+2,preview)
            painter.setPen(QColor('#B7B9CB' if row==0 else '#202432'))
            painter.drawText(x,y+size+17,str(size))
            x += size + 27
    painter.end()
    sheet.save(str(folder/'icon-sizes.png'))
    for index,names in enumerate((('introduction','save-confirmation'),('settings','split-manual'),('rules-help',)),1):
        images = [QImage(str(folder/'100'/f'{name}.png')) for name in names]
        width = max(im.width() for im in images)
        height = 45 + sum(im.height()+35 for im in images)
        page = QImage(width,height,QImage.Format.Format_ARGB32)
        page.fill(QColor('#151822'))
        p = QPainter(page)
        p.setFont(app.font())
        p.setPen(QColor('#F5F3FF'))
        p.drawText(12,25,f'Aseprite Tag Tools v0.4.0 | {label} | Qt 100%')
        y = 45
        for name,im in zip(names,images):
            p.drawText(12,y+18,name)
            p.drawImage(0,y+30,im)
            y += im.height()+35
        p.end()
        page.save(str(folder/f'review-sheet-{index}.png'))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--label',required=True)
    args=parser.parse_args()
    create(args.folder,args.label)
