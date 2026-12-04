"""Southpaw widget roles and approved product artwork; storage identity is unchanged."""
import os
import sys
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPalette, QIcon, QPixmap, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QApplication, QPushButton, QStyle, QProxyStyle

STYLE = """
QWidget { color: #F5F3FF; font-size: 13px; }
QMainWindow, QDialog { background: #151822; }
QLabel { background: transparent; }
QLabel[role="title"] { font-size: 20px; font-weight: 650; }
QLabel[role="section"] { font-size: 16px; font-weight: 600; }
QLabel[role="metric"] { font-size: 17px; font-weight: 650; padding: 4px; }
QLabel[role="muted"] { color: #B7B9CB; }
QLabel[role="warning"] { color: #FFD29B; }
QLabel[role="success"] { color: #8ED4B4; }
QPushButton, QToolButton { background: #202432; border: 1px solid #50566E;
    border-radius: 6px; padding: 7px 12px; min-height: 18px; }
QPushButton:hover, QToolButton:hover { background: #302743; border-color: #9F87E4; }
QPushButton:pressed { background: #393E51; }
QPushButton[role="primary"] { background: #7146BD; color: white; border-color: #7146BD; font-weight: 600; }
QPushButton:checked { background: #302743; border-color: #9F87E4; }
QPushButton[role="primary"]:hover { background: #7B50C9; }
QPushButton[role="primary"]:pressed { background: #6039A6; }
QPushButton:disabled, QToolButton:disabled { color: #9296AC; background: #1B1E2B; border-color: #393E51; }
QPushButton[decisionState="pending"] { color: #FFD29B; background: #352E25; border-color: #8A7049; }
QPushButton[decisionState="keep"] { color: #8ED4B4; background: #243832; border-color: #517766; }
QPushButton[decisionState="change"] { color: #D7C4FF; background: #302743; border-color: #9F87E4; }
QPushButton[decisionState="skip"] { color: #B7B9CB; background: #202432; border-color: #50566E; }
QPushButton[decisionState="blocked"] { color: #FFC0C0; background: #41282D; border-color: #A45C66; }
QPushButton[decisionState]:hover, QPushButton[decisionState]:focus { border-color: #E0D5FF; }
QPushButton:focus, QToolButton:focus, QLineEdit:focus, QTableView:focus, QListView:focus,
QTextEdit:focus, QCheckBox:focus, QRadioButton:focus { border: 1px solid #C5B6FF; }
QLineEdit, QTextEdit, QListView, QTableView, QTreeView { background: #202432;
    border: 1px solid #393E51; border-radius: 4px; selection-background-color: #302743;
    selection-color: #F5F3FF; gridline-color: #393E51; }
QLineEdit { padding: 6px; }
QTableView::item, QListView::item { padding: 5px; }
QTableView::item:selected, QListView::item:selected { background: #302743; color: #F5F3FF; }
QHeaderView::section { background: #1B1E2B; color: #B7B9CB; padding: 7px;
    border: none; border-bottom: 1px solid #393E51; }
QTableCornerButton::section { background: #1B1E2B; border: none; }
QGroupBox { border: 1px solid #393E51; border-radius: 6px; margin-top: 12px; padding: 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; color: #B7B9CB; }
QCheckBox, QRadioButton { spacing: 7px; padding: 3px; }
QRadioButton { background: #202432; border: 1px solid #50566E; border-radius: 6px; padding: 6px 9px; }
QRadioButton:checked { background: #302743; border-color: #9F87E4; }
QRadioButton:disabled { color: #9296AC; border-color: #393E51; }
QCheckBox::indicator, QTableView::indicator { width: 16px; height: 16px;
    border: 2px solid #9296AC; border-radius: 3px; background: #151822; }
QCheckBox::indicator:checked, QTableView::indicator:checked { background: #7146BD; border-color: #C5B6FF; }
QCheckBox::indicator:indeterminate { background: #50566E; border-color: #C5B6FF; }
QCheckBox::indicator:disabled, QTableView::indicator:disabled { background: #1B1E2B; border-color: #393E51; }
QRadioButton::indicator { width: 16px; height: 16px; border-radius: 9px;
    border: 2px solid #9296AC; background: #151822; }
QRadioButton::indicator:checked { background: #7146BD; border-color: #C5B6FF; }
QRadioButton::indicator:disabled { background: #1B1E2B; border-color: #393E51; }
QTabWidget::pane { border: 1px solid #393E51; }
QTabBar::tab { background: #202432; color: #B7B9CB; padding: 8px 14px; border-bottom: 2px solid transparent; }
QTabBar::tab:selected { color: #F5F3FF; background: #302743; border-bottom-color: #9F87E4; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: #1B1E2B; width: 12px; }
QScrollBar:horizontal { background: #1B1E2B; height: 12px; }
QScrollBar::handle { background: #545A74; border-radius: 4px; min-height: 24px; min-width: 24px; }
QScrollBar::handle:hover { background: #9296AC; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QToolTip, QMenu { background: #202432; color: #F5F3FF; border: 1px solid #50566E; padding: 6px; }
QMenu::item:selected { background: #302743; }
QSplitter::handle { background: #393E51; }
"""

ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "assets"


class WorkspaceStyle(QProxyStyle):
    def styleHint(self, hint, option=None, widget=None, returnData=None):
        if hint == QStyle.StyleHint.SH_ScrollBar_Transient:
            return 0
        return super().styleHint(hint, option, widget, returnData)


def indicator_styles():
    paths = {name: (ASSETS / "indicators" / (name + ".svg")).as_posix()
             for name in ("checked", "partial", "blocked")}
    return f"""
    QCheckBox::indicator:checked, QTableView::indicator:checked {{ image: url("{paths['checked']}"); }}
    QCheckBox::indicator:indeterminate, QTableView::indicator:indeterminate {{ image: url("{paths['partial']}"); }}
    QCheckBox::indicator:disabled, QTableView::indicator:disabled {{ image: url("{paths['blocked']}"); }}
    """


def line_icon(name, *, size=20, colors=("#B7B9CB", "#F5F3FF", "#9296AC")):
    path = ASSETS / "icons" / (name + ".svg")
    result = QIcon()
    if not path.exists():
        return result
    svg = path.read_text(encoding="utf-8")
    ratio = QApplication.instance().devicePixelRatio() if QApplication.instance() else 1
    for mode, color in zip((QIcon.Mode.Normal, QIcon.Mode.Active, QIcon.Mode.Disabled), colors):
        renderer = QSvgRenderer(svg.replace("currentColor", color).encode())
        pixmap = QPixmap(round(size * ratio), round(size * ratio))
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        pixmap.setDevicePixelRatio(ratio)
        result.addPixmap(pixmap, mode)
    return result


def apply_theme(app=None):
    app = app or QApplication.instance()
    if not app or app.property("southpaw_theme"):
        return
    # An empty display suffix avoids Qt repeating the product name on native captions.
    app.setApplicationDisplayName("")
    app.setWindowIcon(QIcon(str(ASSETS / "product" / "aseprite-tag-tools.ico")))
    app.setStyle(WorkspaceStyle("Fusion"))
    palette = QPalette()
    for role, value in ((QPalette.ColorRole.Window, "#151822"),
                        (QPalette.ColorRole.Base, "#202432"),
                        (QPalette.ColorRole.AlternateBase, "#1B1E2B"),
                        (QPalette.ColorRole.Text, "#F5F3FF"),
                        (QPalette.ColorRole.WindowText, "#F5F3FF"),
                        (QPalette.ColorRole.Button, "#202432"),
                        (QPalette.ColorRole.ButtonText, "#F5F3FF"),
                        (QPalette.ColorRole.Highlight, "#302743"),
                        (QPalette.ColorRole.HighlightedText, "#F5F3FF")):
        palette.setColor(role, QColor(value))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor("#9296AC"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor("#9296AC"))
    app.setPalette(palette)
    font_id = QFontDatabase.addApplicationFont(str(ASSETS / "fonts" / "PretendardVariable.ttf"))
    bundled = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
    installed = set(QFontDatabase.families())
    if not installed:
        # Windows' offscreen Qt plugin does not enumerate system fonts.
        system_font = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "malgun.ttf")
        font_id = QFontDatabase.addApplicationFont(system_font)
        fallback = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
        installed.update(fallback)
    else:
        fallback = []
    family = bundled[0] if bundled else next((f for f in ("Pretendard Variable", "Segoe UI Variable", "Malgun Gothic", "Segoe UI")
                   if f in installed), fallback[0] if fallback else app.font().family())
    font = QFont(family)
    font.setPixelSize(13)
    app.setFont(font)
    app.setStyleSheet(STYLE + indicator_styles())
    app.setProperty("southpaw_font_family", family)
    app.setProperty("southpaw_theme", True)
    from native_caption import install_caption_theme
    install_caption_theme(app)


def button(text, callback, parent=None, *, primary=False, icon=None):
    widget = QPushButton(text, parent)
    if primary:
        widget.setProperty("role", "primary")
    if icon:
        names = {QStyle.StandardPixmap.SP_DialogHelpButton: "circle-question-mark",
                 QStyle.StandardPixmap.SP_FileDialogDetailedView: "settings-2",
                 QStyle.StandardPixmap.SP_FileIcon: "file-plus",
                 QStyle.StandardPixmap.SP_DirIcon: "folder-plus",
                 QStyle.StandardPixmap.SP_DirOpenIcon: "folder-plus",
                 QStyle.StandardPixmap.SP_TrashIcon: "trash"}
        widget.setIcon(line_icon(icon if isinstance(icon, str) else names.get(icon, "circle-question-mark")))
    widget.clicked.connect(callback)
    return widget


def fit_window(window, width, height):
    available = window.screen().availableGeometry()
    window.resize(min(width, available.width() - 40), min(height, available.height() - 60))
