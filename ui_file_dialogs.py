"""Shared app-themed QFileDialog without changing other tool buttons."""

from contextlib import contextmanager
from pathlib import Path

from PyQt6.QtCore import QLibraryInfo, QSize, QTranslator
from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog, QLabel, QToolButton

from ui_theme import apply_theme, line_icon


NAVIGATION = {
    "backButton": ("arrow-left", "이전 폴더"),
    "forwardButton": ("arrow-right", "다음 폴더"),
    "toParentButton": ("arrow-up", "상위 폴더"),
    "newFolderButton": ("folder-plus", "새 폴더"),
    "listModeButton": ("list", "목록 보기"),
    "detailModeButton": ("list-ordered", "자세히 보기"),
}

NAV_STYLE = """
QToolButton { padding: 4px; background: #202432; border: 1px solid #50566E; }
QToolButton:hover, QToolButton:checked, QToolButton:focus {
    background: #302743; border: 1px solid #B9A2F3;
}
QToolButton:pressed { background: #393E51; }
QToolButton:disabled { background: #1B1E2B; border: 1px solid #393E51; }
"""


@contextmanager
def korean_qt_dialog():
    app = QApplication.instance()
    translator = QTranslator()
    directory = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    installed = translator.load("qtbase_ko", directory) and app.installTranslator(translator)
    try:
        yield
    finally:
        if installed:
            app.removeTranslator(translator)


def create_file_dialog(parent, title, mode, *, start="", name_filter=""):
    apply_theme()
    dialog = QFileDialog(parent)
    # Qt's widget toolbar is required for predictable icons, translation and DWM caption.
    dialog.setOption(QFileDialog.Option.DontUseNativeDialog)
    dialog.setWindowTitle(title)
    dialog.setFileMode(mode)
    if mode == QFileDialog.FileMode.Directory:
        dialog.setOption(QFileDialog.Option.ShowDirsOnly)
    if name_filter:
        dialog.setNameFilter(name_filter)
    # Qt's Korean catalog omits the mnemonic-bearing forms of these two labels.
    for object_name, label in (("lookInLabel", "찾는 위치(&L):"), ("fileTypeLabel", "파일 형식(&T):")):
        widget = dialog.findChild(QLabel, object_name)
        if widget is not None:
            widget.setText(label)
    if start:
        path = Path(start)
        if mode == QFileDialog.FileMode.Directory or path.is_dir():
            dialog.setDirectory(str(path))
        else:
            dialog.setDirectory(str(path.parent))
            if path.is_file():
                dialog.selectFile(path.name)
    for object_name, (icon, label) in NAVIGATION.items():
        button = dialog.findChild(QToolButton, object_name)
        if button is not None:
            button.setStyleSheet(NAV_STYLE)
            button.setFixedSize(34, 34)
            button.setIconSize(QSize(22, 22))
            button.setIcon(line_icon(icon, size=22, colors=("#F5F3FF", "#FFFFFF", "#717990")))
            button.setToolTip(label)
            button.setAccessibleName(label)
    return dialog


def select_work_files(parent):
    return _select(parent, "작업 파일 추가", QFileDialog.FileMode.ExistingFiles,
                   name_filter="Aseprite 파일 (*.ase *.aseprite)")


def select_folder(parent, title, start=""):
    return next(iter(_select(parent, title, QFileDialog.FileMode.Directory, start=start)), "")


def select_aseprite(parent, start=""):
    return next(iter(_select(parent, "Aseprite 실행 파일 선택", QFileDialog.FileMode.ExistingFile,
                             start=start, name_filter="실행 파일 (*.exe)")), "")


def _select(parent, title, mode, **options):
    with korean_qt_dialog():
        dialog = create_file_dialog(parent, title, mode, **options)
        try:
            return dialog.selectedFiles() if dialog.exec() == QDialog.DialogCode.Accepted else []
        finally:
            dialog.deleteLater()
